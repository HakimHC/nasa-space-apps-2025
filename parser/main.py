import json
import base64
import glob
import litellm
import sys
import os
import logging
import boto3
import yaml
from botocore.exceptions import ClientError
from format import ResearchPaper


with open("prompts/scientific_knowledge_architect.yml", "r") as f:
    ska_prompt = yaml.safe_load(f).get('prompt')["system"]

with open("prompts/graph_unifier.yml", "r") as f:
    gu_prompt = yaml.safe_load(f).get('prompt')["system"]


DATA_BASE_DIR = "../scrapper/data"
MODEL = "vertex_ai/gemini-2.5-flash"

os.environ["VERTEXAI_PROJECT"] = "biograph-474111"
os.environ["VERTEXAI_LOCATION"] = "europe-west1"
litellm.enable_json_schema_validation=True

documents = [
    "PMC4136787.pdf",
    "PMC3630201.pdf",
    "PMC11988870.pdf",
    "PMC7998608.pdf",
    "PMC5587110.pdf",
    "PMC8396460.pdf",
    "PMC5666799.pdf",
    "PMC5460236.pdf",
    "PMC6222041.pdf",
    "PMC6813909.pdf",
]

def batch_list(lst, batch_size=5):
    return [lst[i:i + batch_size] for i in range(0, len(lst), batch_size)]

def upload_file_and_presign(file_name: str, bucket: str, object_name: str = None):
    if object_name is None:
        object_name = os.path.basename(file_name)

    s3_client = boto3.client('s3')
    try:
        response = s3_client.upload_file(
            file_name,
            bucket,
            object_name,
            ExtraArgs={"ContentType": "application/pdf"}
        )
    except ClientError as e:
        logging.error(e)
        sys.exit(1)
    url = s3_client.generate_presigned_url(
        'get_object',
        Params={'Bucket': bucket, 'Key': object_name},
        ExpiresIn=3600,
    )
    return url


def generate_graph_from_document(file_name: str, prompt: str, batch_number: int):
    presigned_url = upload_file_and_presign(
        f'{DATA_BASE_DIR}/{file_name}',
        "8520-nasa-space-apps",
        f'upload/{file_name}'
    )

    file_content = [
        {"type": "text", "text": prompt},
        {
            "type": "file",
            "file": {
                "file_id": presigned_url,
            }
        },
    ]

    response = litellm.completion(
        model=MODEL,
        messages=[{"role": "user", "content": file_content}],
        response_format=ResearchPaper
    )

    os.makedirs(f"output/batch{batch_number}/", exist_ok=True)
    with open(f"output/batch{batch_number}/{file_name.split('.')[0]}.json", "w") as f:
        string_json = response.choices[0].message.content
        f.write(json.dumps(json.loads(string_json), indent=4))


def generate_full_graph():
    file_content = [{"type": "text", "text": gu_prompt}]

    for filepath in glob.glob(f"output/batch*/unified.json"):
        with open(filepath, "rb") as f:
            encoded_file = base64.b64encode(f.read()).decode("utf-8")
            base64_url = f"data:text/plain;base64,{encoded_file}"

        file_content.append({
            "type": "file",
            "file": {
                "file_data": base64_url,
            }
        })

    response = litellm.completion(
        model=MODEL,
        messages=[{"role": "user", "content": file_content}],
        response_format=ResearchPaper
    )

    with open(f"output/unified.json", "w") as f:
        string_json = response.choices[0].message.content
        f.write(json.dumps(json.loads(string_json), indent=4))

def unify_graphs_in_batch(batch_number: int):
    file_content = [{"type": "text", "text": gu_prompt}]

    for filepath in glob.glob(f"output/batch{batch_number}/*.json"):
        with open(filepath, "rb") as f:
            encoded_file = base64.b64encode(f.read()).decode("utf-8")
            base64_url = f"data:text/plain;base64,{encoded_file}"

        file_content.append({
            "type": "file",
            "file": {
                "file_data": base64_url,
            }
        })

    response = litellm.completion(
        model=MODEL,
        messages=[{"role": "user", "content": file_content}],
        response_format=ResearchPaper
    )

    with open(f"output/batch{batch_number}/unified.json", "w") as f:
        string_json = response.choices[0].message.content
        f.write(json.dumps(json.loads(string_json), indent=4))


batches = batch_list(documents)

for idx, batch in enumerate(batches):
    print(f"Processing batch: {batch}")
    for file in batch:
        print(f"Processing file: {file}")
        generate_graph_from_document(
            file_name=file,
            prompt=ska_prompt,
            batch_number=idx
        )
    unify_graphs_in_batch(idx)

generate_full_graph()
