import requests
import json

with open('images/example1.png', 'rb') as f:
    files = {'image': f}
    response = requests.post('http://localhost:5000/', files=files)

print(response.status_code)
payload = response.json()
pipeline = payload.get('pipeline', {})

print('detections:', len(payload.get('points', [])))
print('stages:', list(pipeline.keys()))

stage_1 = pipeline.get('stage_1_floor_plan_parsing', {})
print('walls:', stage_1.get('walls_detected'))
print('doors:', stage_1.get('doors_detected'))
print('windows:', stage_1.get('windows_detected'))

recommendations = pipeline.get('stage_4_material_tradeoff', {}).get('recommendations', [])
if recommendations:
    print('first recommendation:')
    print(json.dumps(recommendations[0], indent=2))
else:
    print('no recommendations returned')
