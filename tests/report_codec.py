"""Check the actual browser codec against the offline reader (Node 18+, Python)."""
import json
from pathlib import Path
import random
import string
import subprocess
import sys

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from tools.read_report import decode, unbase45

assert unbase45("BB8")==b"AB"
assert unbase45("%69 VD92EX0")==b"Hello!!"
rng=random.Random(567)
sample="The Fixer Upper 2.1.3 trial 2 / Rumble Lab\n"+"".join(
    f"{n+1} FF event7 045e:028e USB mix {10000+n*1800}/34560 200ms sent good\n"
    for n in range(12))
noise="".join(rng.choice(string.ascii_letters+string.digits) for _ in range(3400))
reports=["Short\n", "a"*530, "b"*531, sample, sample+"Other report", noise, noise+"\n\n  ", sample*12]
program="""
const fs=require('fs');
const qrcode=require('./support/vendor/qrcode.js');
eval(fs.readFileSync('support/qr-report.js','utf8')+';global.codec=FlightQR;');
(async()=>{
 const results=[];
 for(const report of JSON.parse(fs.readFileSync(0,'utf8'))){
  const raw=codec.plain(report),packed=await codec.pack(report,raw);
  for(const part of packed||raw){
   const q=qrcode(0,'M');
   q.addData(part,packed?'Alphanumeric':'Byte');q.make();
   if(q.getModuleCount()>93)throw Error('QR too dense');
  }
  results.push({raw,packed});
 }
 global.CompressionStream=undefined;
 if(await codec.pack('a'.repeat(600),['a','b']))throw Error('Expected plain fallback');
 process.stdout.write(JSON.stringify(results));
})().catch(e=>{console.error(e);process.exitCode=1;});
"""
output=json.loads(subprocess.check_output(["node","-e",program],input=json.dumps(reports).encode(),cwd=root))
for report,result in zip(reports,output):
    stored=result["raw"]
    assert (stored[0] if len(stored)==1 else "".join(x.split("\n",1)[1] for x in stored))==report
    if result["packed"]:
        pages=result["packed"]
        assert len(pages)<len(stored)
        assert decode(list(reversed(pages))+[pages[0]])==report
assert not output[0]["packed"] and not output[1]["packed"]
assert len(output[2]["packed"])==1
assert len(output[3]["packed"])==1
multi=output[5]["packed"]
assert len(multi)>1
changed=multi[0][:-2]+("B" if multi[0][-2]=="A" else "A")+":"
for broken in [[],multi[1:],multi+[changed],[changed]+multi[1:],multi+output[3]["packed"],[multi[0][:-1]]]:
    try:
        decode(broken)
    except ValueError:
        continue
    raise AssertionError("Invalid or incomplete report accepted")
print("QR codec passed short, full, large, mixed, duplicate, damaged, missing and out-of-order reports.")
