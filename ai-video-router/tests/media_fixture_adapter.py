"""Offline-only adapter: synthesize a solid-color clip, with no network access."""
import json
from pathlib import Path
import subprocess
import sys

job = json.load(sys.stdin.buffer)
parameters = job['parameters']
width, height = (int(v) for v in parameters['ratio'].split(':'))
outputs = []
for index, target in enumerate(job['outputs']):
    path = Path(job['output_root']) / f'fixture-{index}.mp4'
    subprocess.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i', f'color=c=blue:s={width*16}x{height*16}:r=5:d={parameters["duration"]}', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', str(path)], check=True, capture_output=True)
    outputs.append({'target': target, 'source': str(path)})
json.dump({'outputs': outputs, 'provider_job_id': 'offline-fixture-local'}, sys.stdout)
