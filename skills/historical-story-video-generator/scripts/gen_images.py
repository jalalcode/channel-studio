import sys, time, torch, json
from diffusers import AutoPipelineForText2Image
torch.set_num_threads(4)
model = sys.argv[1]; jobs = json.load(open(sys.argv[2]))
pipe = AutoPipelineForText2Image.from_pretrained(model, torch_dtype=torch.float32)
for j in jobs:
    t = time.time()
    g = torch.Generator().manual_seed(j.get('seed', 1))
    im = pipe(prompt=j['prompt'], negative_prompt=None, num_inference_steps=j.get('steps', 4),
              guidance_scale=0.0, width=j.get('w', 512), height=j.get('h', 512), generator=g).images[0]
    im.save(j['out']); print(j['out'], round(time.time() - t, 1), 's', flush=True)
