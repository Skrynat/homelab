#!/usr/bin/env python3
"""Skrynat local LLM hardware benchmark, v1.0. Python standard library only.

Run: python3 skrynat_llm_bench.py
One model: python3 skrynat_llm_bench.py --model Qwen
Quick pilot: python3 skrynat_llm_bench.py --model Qwen --profile pilot
Resume: python3 skrynat_llm_bench.py --resume ~/AI/benchmarks/skrynat-YYYYMMDD-HHMMSS
Results: ~/AI/benchmarks/<run>/ and adjacent .tar.zst (or .tar.gz).
Stop llama-server first. Keep the machine otherwise idle. No sudo or installs.
Performance only: quantized KV cache and alternative backends require quality validation.
"""
import argparse
import csv
import datetime as dt
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import shlex
import shutil
import signal
import struct
import subprocess
import sys
import time

VERSION = "1.0"
GIB = 1024**3
MIB = 1024**2
DEFAULT = dict(ngl=0, ncmoe=0, threads=6, affinity="", fa="auto",
               k="f16", v="f16", batch=2048, ubatch=512, kv_cpu=0,
               load="auto", device="Vulkan0")

def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()

def dump(path, obj):
    path = Path(path)
    temp = path.with_name(path.name + ".tmp")
    temp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    temp.replace(path)

def read(path, default=""):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return default

def integer(path):
    try:
        return int(read(path))
    except ValueError:
        return None

def run_capture(cmd, timeout=30):
    try:
        p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           text=True, timeout=timeout, errors="replace")
        return p.stdout
    except (OSError, subprocess.TimeoutExpired) as e:
        return str(e)

def slug(s):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", s).strip("._")[:100] or "model"

def gguf_meta(path):
    """Read only selected scalar metadata; skip large tokenizer arrays without loading weights."""
    sizes = {0:1,1:1,2:2,3:2,4:4,5:4,6:4,7:1,10:8,11:8,12:8}
    formats = {0:"B",1:"b",2:"H",3:"h",4:"I",5:"i",6:"f",7:"?",10:"Q",11:"q",12:"d"}
    with path.open("rb") as f:
        def unpack(fmt):
            n = struct.calcsize("<"+fmt)
            b = f.read(n)
            if len(b) != n: raise ValueError("truncated GGUF header")
            return struct.unpack("<"+fmt, b)[0]
        def skip(n):
            if n < 0 or f.tell()+n > path.stat().st_size: raise ValueError("invalid GGUF length")
            f.seek(n, 1)
        def string(keep):
            n = unpack("Q")
            if not keep:
                skip(n); return None
            if n > 1024*1024: raise ValueError("unexpected large metadata string")
            b = f.read(n)
            if len(b) != n: raise ValueError("truncated metadata string")
            return b.decode("utf-8", "replace")
        def value(t, keep=False):
            if t in sizes:
                if keep: return unpack(formats[t])
                skip(sizes[t]); return None
            if t == 8: return string(keep)
            if t == 9:
                sub, n = unpack("I"), unpack("Q")
                if sub in sizes: skip(n*sizes[sub])
                else:
                    if n > 10_000_000: raise ValueError("unexpected large array")
                    for _ in range(n): value(sub)
                return None
            raise ValueError(f"unknown GGUF type {t}")
        if f.read(4) != b"GGUF": raise ValueError("not a little-endian GGUF")
        ver = unpack("I")
        if ver not in (2,3): raise ValueError(f"unsupported GGUF version {ver}")
        tensors, count = unpack("Q"), unpack("Q")
        if count > 100_000: raise ValueError("unexpected metadata count")
        out = {"gguf_version":ver,"tensor_count":tensors}
        for _ in range(count):
            key, typ = string(True), unpack("I")
            keep = key in ("general.architecture","general.name","general.type",
                           "split.count","split.no") or key.endswith(
                               (".block_count",".context_length",".expert_count",".expert_used_count"))
            val = value(typ, keep)
            if keep and val is not None: out[key] = val
        return out

def discover(root, filters):
    models = []
    for path in sorted(root.rglob("*.gguf")):
        if re.search(r"mmproj|vision.projector|embedding", path.name, re.I): continue
        if re.search(r"-\d{5}-of-\d{5}\.gguf$", path.name) and "-00001-of-" not in path.name: continue
        if filters and not any(x.lower() in str(path.relative_to(root)).lower() for x in filters): continue
        try:
            meta = gguf_meta(path)
        except (OSError, ValueError) as e:
            print(f"Skipping {path.name}: {e}", flush=True); continue
        arch = meta.get("general.architecture","")
        blocks = int(meta.get(arch+".block_count",0))
        if not blocks:
            print(f"Skipping {path.name}: no supported block count",flush=True); continue
        stat = path.stat()
        name = slug(path.parent.name+"--"+path.stem)
        ident = name+"-"+hashlib.sha256(str(path).encode()).hexdigest()[:8]
        models.append(dict(id=ident, path=str(path.resolve()), bytes=stat.st_size, mtime_ns=stat.st_mtime_ns,
                           blocks=blocks, experts=int(meta.get(arch+".expert_count",0)),
                           context=int(meta.get(arch+".context_length",0)), meta=meta))
    return models

def gpu_paths():
    return [d for d in sorted(Path("/sys/class/drm").glob("card[0-9]*/device"))
            if (d/"mem_info_vram_total").exists()]

def meminfo():
    result={}
    for line in read("/proc/meminfo").splitlines():
        m=re.match(r"(\w+):\s+(\d+)\s+kB",line)
        if m: result[m[1]]=int(m[2])*1024
    return result

def sample(gpus):
    result = {"timestamp":utc()}
    mem=meminfo()
    for name in ("MemAvailable","MemFree","Cached","SwapFree","SwapTotal"):
        result[name+"_bytes"]=mem.get(name)
    for l in read("/proc/vmstat").splitlines():
        if l.startswith(("pswpin ","pswpout ","pgmajfault ")):
            k,v=l.split(); result[k]=int(v)
    cpu=read("/proc/stat").splitlines()
    if cpu:
        vals=list(map(int,cpu[0].split()[1:9]))
        result["cpu_ticks"]=sum(vals); result["cpu_idle_ticks"]=sum(vals[3:5])
    for i,g in enumerate(gpus):
        for k in ("mem_info_vram_used","mem_info_gtt_used","gpu_busy_percent","mem_busy_percent"):
            result[f"gpu{i}_{k}"]=integer(g/k)
        for h in sorted(g.glob("hwmon/hwmon*")):
            for p in sorted(h.glob("temp*_input")):
                v=integer(p)
                if v is not None:
                    label=read(p.with_name(p.name.replace("_input","_label")),p.stem)
                    result[f"gpu{i}_temp_{label}_C"]=v/1000
            for p in sorted(h.glob("power*_average")):
                v=integer(p)
                if v is not None: result[f"gpu{i}_{p.stem}_W"]=v/1e6
    for h in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
        if read(h/"name") != "coretemp": continue
        for p in sorted(h.glob("temp*_input")):
            v=integer(p)
            if v is not None:
                label=read(p.with_name(p.name.replace("_input","_label")),p.stem)
                result[f"cpu_temp_{label}_C"]=v/1000
    for domain in sorted(Path("/sys/class/powercap").glob("intel-rapl:*")):
        if ":" in domain.name[11:]: continue
        v=integer(domain/"energy_uj")
        if v is not None: result["cpu_rapl_"+domain.name+"_energy_uj"]=v
    return result

def peak(samples, key, minimum=False):
    values=[x[key] for x in samples if isinstance(x.get(key),(int,float))]
    return (min if minimum else max)(values) if values else None

def max_matching(samples, pattern):
    values=[v for s in samples for k,v in s.items() if re.match(pattern,k) and isinstance(v,(int,float))]
    return max(values) if values else None

def active_llama():
    found=[]
    for p in Path("/proc").glob("[0-9]*/comm"):
        if read(p) in ("llama-server","llama-cli","llama-bench"):
            found.append(str(p.parent.name)+":"+read(p))
    return found

def stop_process(p):
    if p.poll() is not None: return
    try: os.killpg(p.pid,signal.SIGTERM)
    except ProcessLookupError: pass
    try: p.wait(8)
    except subprocess.TimeoutExpired:
        try: os.killpg(p.pid,signal.SIGKILL)
        except ProcessLookupError: pass
        p.wait()

def rows_from(path):
    result=[]
    for line in read(path).splitlines():
        try: r=json.loads(line)
        except json.JSONDecodeError: continue
        if isinstance(r,dict) and isinstance(r.get("avg_ts"),(int,float)) and math.isfinite(r["avg_ts"]):
            result.append(r)
    return result

def score(r):
    return r.get("tg",0) if r.get("status")=="ok" else -1

def best(results, count=1):
    good=[r for r in results if score(r)>0]
    # Retain strong prefill as well as decode; do not let a 13-layer cliff win on generation alone.
    maxpp=max((r.get("pp",0) for r in good),default=0)
    balanced=[r for r in good if not maxpp or r.get("pp",0)>=0.70*maxpp]
    return sorted(balanced or good,key=score,reverse=True)[:count]

def cfg(base, **changes):
    return dict(base, **changes)

class Suite:
    def __init__(self,args,root,manifest):
        self.args=args; self.root=root; self.manifest=manifest
        self.gpus=gpu_paths()
        self.bench=manifest["bench"]
        self.devices=manifest["devices"]
        self.jobs=0
        self.available_vram=manifest["available_vram"]
        self.pcores=manifest["pcores"]; self.ecores=manifest["ecores"]
        self.physical=manifest["physical"]
        self.all_threads=manifest["all_threads"]
        self.cache={}
        self.thermal_stop=False
        self.finished=[]
    def run(self,m,stage,c,depth=0,gen=128,prompt=512,reps=2):
        spec=dict(model=m["id"],config=c,depth=depth,prompt=prompt,gen=gen,reps=reps)
        key=hashlib.sha256(json.dumps(spec,sort_keys=True).encode()).hexdigest()[:16]
        if key in self.cache: return self.cache[key]
        folder=self.root/"models"/m["id"]/"tests"/key
        folder.mkdir(parents=True,exist_ok=True)
        receipt=folder/"result.json"
        if receipt.exists():
            old=json.loads(receipt.read_text())
            if old.get("status")!="interrupted" and not(self.args.retry_failed and old.get("status")!="ok"):
                self.cache[key]=old; return old
            # Keep every previous attempt, including interrupted runs.
            archive=folder/"prior"/dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            archive.mkdir(parents=True)
            for f in folder.iterdir():
                if f.is_file(): shutil.move(str(f),archive/f.name)
        cmd=[self.bench,"--offline","-m",m["path"],"-o","jsonl","--progress",
             "-ngl",str(c["ngl"]),"-ncmoe",str(c["ncmoe"]),"-t",str(c["threads"]),
             "-fa",c["fa"],"-ctk",c["k"],"-ctv",c["v"],"-b",str(c["batch"]),
             "-ub",str(c["ubatch"]),"-nkvo",str(c["kv_cpu"]),"-lm",c["load"],
             "-dev",c["device"],"-d",str(depth),"-p",str(prompt),"-n",str(gen),"-r",str(reps)]
        if c["affinity"]: cmd=["taskset","-c",c["affinity"]]+cmd
        result=dict(spec,stage=stage,command=cmd,started=utc(),status="running")
        dump(folder/"command.json",result)
        (folder/"command.txt").write_text(shlex.join(cmd)+"\n")
        self.jobs+=1
        print(f'[{self.jobs:03}] {Path(m["path"]).parent.name} | {stage} | '
              f'ngl={c["ngl"]} moeCPU={c["ncmoe"]} t={c["threads"]} d={depth} '
              f'fa={c["fa"]} cache={c["k"]}/{c["v"]}',flush=True)
        started=time.monotonic(); readings=[]; reason=""; proc=None
        try:
            with (folder/"raw.jsonl").open("w") as out, (folder/"stderr.log").open("w") as err, (folder/"telemetry.jsonl").open("w") as tele:
                proc=subprocess.Popen(cmd,stdout=out,stderr=err,start_new_session=True)
                lows=0
                while proc.poll() is None:
                    s=sample(self.gpus)
                    readings.append(s); tele.write(json.dumps(s)+"\n"); tele.flush()
                    if time.monotonic()-started > self.args.timeout:
                        reason="timeout"; break
                    if isinstance(s.get("MemAvailable_bytes"),int) and s["MemAvailable_bytes"]<768*MIB:
                        lows+=1
                    else: lows=0
                    if lows>=3:
                        reason="low_available_memory"; break
                    cpu_t=[v for k,v in s.items() if k.startswith("cpu_temp_") and isinstance(v,(float,int))]
                    gpu_t=[v for k,v in s.items() if re.match(r"gpu\d+_temp_",k) and isinstance(v,(float,int))]
                    if (cpu_t and max(cpu_t)>=95) or (gpu_t and max(gpu_t)>=105):
                        reason="thermal_limit"; self.thermal_stop=True; break
                    time.sleep(self.args.sample_interval)
                if reason: stop_process(proc)
                code=proc.wait()
        except KeyboardInterrupt:
            if proc: stop_process(proc)
            result.update(status="interrupted",finished=utc(),seconds=round(time.monotonic()-started,2))
            dump(receipt,result); raise
        except OSError as e:
            if proc: stop_process(proc)
            code=-1; reason=str(e)
        rows=rows_from(folder/"raw.jsonl")
        pp=[r["avg_ts"] for r in rows if r.get("n_prompt",0)>0 and not r.get("n_gen",0)]
        tg=[r["avg_ts"] for r in rows if r.get("n_gen",0)>0 and not r.get("n_prompt",0)]
        ok=not reason and code==0 and (not prompt or bool(pp)) and (not gen or bool(tg))
        result.update(status="ok" if ok else "failed",reason=reason,exit_code=code,
                      seconds=round(time.monotonic()-started,2),finished=utc(),
                      pp=pp[0] if pp else 0,tg=tg[0] if tg else 0,measurements=rows,
                      min_mem_available=peak(readings,"MemAvailable_bytes",True),
                      peak_vram=peak(readings,"gpu0_mem_info_vram_used"),
                      peak_gtt=peak(readings,"gpu0_mem_info_gtt_used"),
                      peak_cpu_temp_C=max_matching(readings,r"cpu_temp_"),
                      peak_gpu_temp_C=max_matching(readings,r"gpu0_temp_"),
                      swapout_delta=(readings[-1].get("pswpout",0)-readings[0].get("pswpout",0)) if readings else None)
        dump(receipt,result); self.cache[key]=result
        print(f'    {result["status"]}: pp={result["pp"]:.2f} tg={result["tg"]:.2f} {reason}',flush=True)
        if self.thermal_stop:
            raise KeyboardInterrupt("Thermal guard stopped the suite; inspect cooling before resuming.")
        time.sleep(self.args.cooldown)
        return result

    def tune(self,m):
        reps=self.args.screen_reps
        run=lambda stage,c,**kw:self.run(m,stage,c,reps=kw.pop("reps",reps),**kw)
        base=cfg(DEFAULT,device=self.devices[0] if self.devices else "none",threads=min(6,self.all_threads))
        estimate=max(1,min(m["blocks"],round(m["blocks"]*self.available_vram/max(m["bytes"],1))))
        if self.args.profile=="pilot":
            layers=sorted(set([0,max(1,estimate-2),estimate,min(m["blocks"],estimate+2)]))
        else:
            layers=sorted(set([0,max(1,estimate//2)]+[x for x in range(estimate-4,estimate+5) if 0<x<=m["blocks"]]))
            if "qwen3.6" in m["path"].lower(): layers=sorted(set(layers+list(range(8,15))))
        if not self.devices: layers=[0]
        all_results=[run("layers",cfg(base,ngl=l)) for l in layers]
        top=best(all_results,2)
        if not top:
            print("No usable configuration for "+m["path"],flush=True)
            return
        if self.args.profile=="pilot":
            self.final(m,top[:1]); return
        # Keep distinct offload strategies; full GPU non-expert layers, selected CPU experts.
        if m["experts"]>0 and self.devices:
            center=max(0,m["blocks"]-estimate)
            candidates=sorted(set([m["blocks"]]+[x for x in (center-4,center,center+4) if 0<=x<=m["blocks"]]))
            moe=[run("moe",cfg(base,ngl=m["blocks"]+1,ncmoe=n)) for n in candidates]
            all_results+=moe
            top=best(all_results,2)
            # Preserve fastest feasible MoE option for the thread comparison if it differs.
            if best(moe) and all(x["config"]!=best(moe)[0]["config"] for x in top):
                top=top[:1]+best(moe)
        # Explore CPU threading and affinity on the leading two hardware layouts.
        tuned=[]
        for candidate in top:
            start=candidate["config"]
            threads=sorted(set(x for x in [4,6,8,12,14,self.all_threads] if 0<x<=self.all_threads))
            rr=[run("threads",cfg(start,threads=t)) for t in threads]
            if shutil.which("taskset"):
                for cpus in (self.pcores,self.physical,self.ecores,(self.pcores+self.ecores), self.manifest.get("pthreads",[])):
                    if cpus:
                        rr.append(run("affinity",cfg(start,threads=len(cpus),affinity=",".join(map(str,cpus)))))
            tuned += best([candidate]+rr,1)
        # Compare Flash Attention and batch sizes for both leading layouts.
        finalists=[]
        for candidate in tuned:
            start=candidate["config"]
            r=[candidate]+[run("flash",cfg(start,fa=f)) for f in ("on","off")]
            winner=best(r)[0]
            s=winner["config"]
            batch=[winner]+[run("batch",cfg(s,batch=b,ubatch=u)) for b,u in
                            [(512,128),(1024,256),(1024,512),(2048,256),(2048,1024)]]
            if winner["config"]["ngl"]>0:
                batch.append(run("kv_location",cfg(s,kv_cpu=1)))
            finalists+=best(batch,1)
        # Compare each finalist at meaningful context. f16 is the quality baseline.
        candidate_list=[]
        for winner in finalists:
            start=winner["config"]
            # Quantized KV is a distinct experimental quality tradeoff.
            for k,v in [("f16","f16"),("q8_0","q8_0"),("q4_0","q4_0")]:
                deep=4096
                if m["context"] and deep+512>m["context"]: deep=0
                c=cfg(start,k=k,v=v,fa="on" if k!="f16" else start["fa"])
                rr=run("cache",c,depth=deep)
                if score(rr)>0: candidate_list.append(rr)
        if not candidate_list: candidate_list=finalists
        # Preserve best f16 and best quantized candidate separately for further testing.
        chosen=[]
        for group in [[r for r in candidate_list if r["config"]["k"]=="f16" and r["config"]["v"]=="f16"],
                      [r for r in candidate_list if r["config"]["k"]!="f16" or r["config"]["v"]!="f16"]]:
            chosen+=best(group,1)
        if not chosen: chosen=best(candidate_list,1)
        self.final(m,chosen)

    def final(self,m,chosen):
        if self.args.profile=="pilot": depths=[0,4096]
        else: depths=[0,4096,8192,16384,24576,31744]
        depths=[d for d in depths if not m["context"] or d+512<=m["context"]]
        for rank,r in enumerate(chosen,1):
            c=r["config"]
            series=[]
            for depth in depths:
                result=self.run(m,f"final_{rank}",c,depth=depth,reps=self.args.final_reps)
                series.append(dict(depth=depth,status=result["status"],pp=result["pp"],tg=result["tg"]))
                # Skip deeper contexts on memory pressure, not merely unsupported cache type.
                if result["status"]!="ok" and result.get("reason")=="low_available_memory": break
            if self.args.profile!="pilot" and series and any(x["status"]=="ok" for x in series):
                stable=next((x["depth"] for x in reversed(series) if x["status"]=="ok" and x["depth"]<=16384),0)
                self.run(m,f"stability_{rank}",c,depth=stable,prompt=0,gen=512,reps=self.args.final_reps)
            folder=self.root/"models"/m["id"]
            dump(folder/f"candidate_{rank}.json",dict(config=c,series=series,
                note="Benchmark candidate only. Validate in llama-server at target context; quantized KV may affect quality."))
        self.finished.append(m["id"])

def topology():
    allowed=set(os.sched_getaffinity(0))
    groups={}
    for cpu in sorted(allowed):
        d=Path(f"/sys/devices/system/cpu/cpu{cpu}/topology")
        core=(read(d/"physical_package_id","0"),read(d/"core_id",str(cpu)))
        groups.setdefault(core,[]).append(cpu)
    p=[min(v) for v in groups.values() if len(v)>1]
    e=[v[0] for v in groups.values() if len(v)==1]
    physical=[min(v) for v in groups.values()]
    return p,e,physical,len(allowed),[cpu for v in groups.values() if len(v)>1 for cpu in v]

def inventory(root,bench):
    info=root/"system-info"; info.mkdir(exist_ok=True)
    commands={"cpu":["lscpu"],"topology":["lscpu","-e"],"memory":["free","-h"],
              "kernel":["uname","-srmo"],"bench-help":[bench,"--help"],
              "bench-version":[bench,"--version"],"devices":[bench,"--list-devices"],
              "server-help":["llama-server","--help"],"temperatures":["sensors"]}
    for name,cmd in commands.items(): (info/(name+".txt")).write_text(run_capture(cmd))
    (info/"packages.txt").write_text("\n".join(l for l in run_capture(["pacman","-Q"]).splitlines()
        if re.match(r"^(llama-cpp|ggml|vulkan|mesa|linux|rocm|hip)",l))+"\n")
    (info/"cpu-governors.txt").write_text("\n".join(f"{p}:{read(p)}" for p in
        sorted(Path("/sys/devices/system/cpu/cpufreq").glob("policy*/scaling_governor")))+"\n")
    dump(info/"initial-telemetry.json",sample(gpu_paths()))
    return (info/"bench-help.txt").read_text(),(info/"devices.txt").read_text()

def summarize(root):
    records=[]
    for path in sorted(root.glob("models/*/tests/*/result.json")):
        r=json.loads(path.read_text())
        c=r.get("config",{})
        record=dict(model=r["model"],stage=r["stage"],status=r["status"],reason=r.get("reason",""),
                    depth=r["depth"],prompt=r["prompt"],gen=r["gen"],reps=r["reps"],
                    pp=r.get("pp"),tg=r.get("tg"),seconds=r.get("seconds"),
                    peak_vram=r.get("peak_vram"),peak_gtt=r.get("peak_gtt"),
                    min_mem_available=r.get("min_mem_available"),swapout_delta=r.get("swapout_delta"),
                    peak_cpu_temp_C=r.get("peak_cpu_temp_C"),peak_gpu_temp_C=r.get("peak_gpu_temp_C"),
                    relative_log=str(path.parent.relative_to(root)),**c)
        records.append(record)
    fields=list(dict.fromkeys(k for r in records for k in r)) or ["model","status"]
    def csv_write(path,data):
        with path.open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data)
    csv_write(root/"master-results.csv",records)
    for name in sorted(set(r["model"] for r in records)):
        csv_write(root/"models"/name/"summary.csv",[r for r in records if r["model"]==name])
    (root/"errors.log").write_text("\n".join(f'{r["model"]} {r["stage"]} {r["status"]} {r["reason"]} {r["relative_log"]}'
        for r in records if r["status"]!="ok")+"\n")
    return records

def package(root):
    suffix=".tar.zst" if shutil.which("zstd") else ".tar.gz"
    dest=root.parent/(root.name+suffix)
    temp=root.parent/(root.name+".partial"+suffix)
    cmd=["tar","--zstd" if suffix==".tar.zst" else "-z","-cf",str(temp),"-C",str(root.parent),root.name]
    subprocess.run(cmd,check=True)
    temp.replace(dest)
    return dest

def main():
    p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--models-dir",type=Path,default=Path.home()/"AI/models")
    p.add_argument("--output-dir",type=Path,default=Path.home()/"AI/benchmarks")
    p.add_argument("--model",action="append",default=[],help="case-insensitive substring; repeat to select several")
    p.add_argument("--profile",choices=["full","pilot"],default="full")
    p.add_argument("--screen-reps",type=int,default=2)
    p.add_argument("--final-reps",type=int,default=3)
    p.add_argument("--timeout",type=int,default=1200,help="seconds per configuration")
    p.add_argument("--cooldown",type=float,default=3)
    p.add_argument("--sample-interval",type=float,default=1)
    p.add_argument("--resume",type=Path)
    p.add_argument("--retry-failed",action="store_true")
    p.add_argument("--list",action="store_true",help="list selected models and exit without benchmarking")
    args=p.parse_args()
    if min(args.screen_reps,args.final_reps,args.timeout)<1 or args.sample_interval<=0 or args.cooldown<0:
        p.error("invalid repetitions or timing values")
    if args.resume:
        root=args.resume.expanduser().resolve()
        manifest=json.loads((root/"manifest.json").read_text())
        if manifest["version"]!=VERSION: p.error("resume requires same runner version")
        for k,v in manifest["settings"].items(): setattr(args,k,v)
        models=manifest["models"]
        for m in models:
            try: st=Path(m["path"]).stat()
            except OSError: p.error("model missing: "+m["path"])
            if st.st_size!=m["bytes"] or st.st_mtime_ns!=m["mtime_ns"]: p.error("model changed: "+m["path"])
        bench=shutil.which("llama-bench")
        if not bench or bench!=manifest["bench"] or run_capture([bench,"--version"])!=manifest["bench_version"]:
            p.error("benchmark version changed; start a new run")
    else:
        models=discover(args.models_dir.expanduser().resolve(),args.model)
        if not models: p.error("no supported GGUF files found")
        for m in models:
            print(f'{Path(m["path"]).parent.name}: {m["bytes"]/GIB:.2f} GiB, {m["blocks"]} blocks, '
                  f'{m["experts"]} experts, max context={m["context"] or "unknown"}',flush=True)
        if args.list: return 0
        bench=shutil.which("llama-bench")
        if not bench: p.error("llama-bench not installed")
        root=args.output_dir.expanduser().resolve()/("skrynat-"+dt.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
        root.mkdir(parents=True,exist_ok=False)
    if args.list:
        for m in models: print(m["path"])
        return 0
    existing=active_llama()
    if existing: p.error("Stop the active llama processes first: "+", ".join(existing))
    lockdir=Path.home()/".cache/skrynat-llm-bench"
    lockdir.mkdir(parents=True,exist_ok=True)
    with (lockdir/"run.lock").open("w") as lock:
        try: fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError: p.error("another benchmark suite is already running")
        if not args.resume:
            helptext,devtext=inventory(root,bench)
            required=["--offline","--progress","--n-depth","--n-cpu-moe","--flash-attn","--cache-type-k","--load-mode"]
            missing=[f for f in required if f not in helptext]
            if missing: p.error("unsupported installed bench options: "+", ".join(missing))
            # Prefer Vulkan; HIP/CUDA comparisons only when an actual backend is detected in a separate run.
            devices=re.findall(r"^\s*(Vulkan\d+):",devtext,re.M)
            gpus=gpu_paths(); free=0
            if gpus:
                g=gpus[0]; free=max(0,(integer(g/"mem_info_vram_total") or 0)-(integer(g/"mem_info_vram_used") or 0))
            if devices and not free: free=6*GIB
            pc,ec,physical,threads,pthreads=topology()
            settings={k:getattr(args,k) for k in ["profile","screen_reps","final_reps","timeout","cooldown","sample_interval"]}
            manifest=dict(version=VERSION,created=utc(),bench=bench,bench_version=run_capture([bench,"--version"]),
                          devices=devices,available_vram=free,pcores=pc,ecores=ec,physical=physical,
                          all_threads=threads,pthreads=pthreads,settings=settings,models=models)
            dump(root/"manifest.json",manifest)
            shutil.copy2(Path(__file__).resolve(),root/"runner.py")
        print(f"Results directory: {root}\nProfile: {manifest['settings']['profile']} | {len(models)} model(s)\n"
              "Ctrl+C safely stops the current test and saves completed results. Full suite may take many hours.",flush=True)
        suite=Suite(args,root,manifest); status="complete"
        try:
            for m in models: suite.tune(m)
        except KeyboardInterrupt as e:
            status="interrupted"; print(f"\nStopped. {e}",flush=True)
        except Exception as e:
            status="error"; print(f"\nUnexpected error: {e}",flush=True)
            raise
        finally:
            recs=summarize(root)
            dump(root/"run-status.json",dict(status=status,updated=utc(),tests=len(recs),
                   successful=sum(r["status"]=="ok" for r in recs),models_finished=suite.finished))
            try:
                archive=package(root); print(f"Results archive: {archive}",flush=True)
            except (OSError,subprocess.CalledProcessError) as e:
                print(f"Archive failed ({e}); raw results remain in {root}",flush=True)
            print(f"Resume: python3 {shlex.quote(str(Path(__file__).resolve()))} --resume {shlex.quote(str(root))}",flush=True)
        return 130 if status=="interrupted" else 0

def handle_sigterm(signum, frame):
    raise KeyboardInterrupt("SIGTERM")

if __name__=="__main__":
    signal.signal(signal.SIGTERM, handle_sigterm)
    sys.exit(main())
