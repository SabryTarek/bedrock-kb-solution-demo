import boto3
import os
import time

def start_ingestion(kb_id):
    session = boto3.session.Session()
    client = session.client('bedrock-agent', region_name=os.environ.get('AWS_DEFAULT_REGION', 'us-west-2'))
    
    # List data sources
    try:
        response = client.list_data_sources(knowledgeBaseId=kb_id)
        data_sources = response['dataSourceSummaries']
        if not data_sources:
            print("No data sources found.")
            return
        
        ds_id = data_sources[0]['dataSourceId']
        print(f"Found Data Source ID: {ds_id}")
        
        # Start ingestion
        response = client.start_ingestion_job(
            knowledgeBaseId=kb_id,
            dataSourceId=ds_id
        )
        ingestion_job = response['ingestionJob']
        job_id = ingestion_job['ingestionJobId']
        print(f"Started Ingestion Job ID: {job_id}")
        
        # Wait for completion (optional, but good for verification)
        while True:
            response = client.get_ingestion_job(
                knowledgeBaseId=kb_id,
                dataSourceId=ds_id,
                ingestionJobId=job_id
            )
            status = response['ingestionJob']['status']
            print(f"Job Status: {status}")
            if status in ['COMPLETE', 'FAILED']:
                break
            time.sleep(5)
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    # KB ID from Stack 2 output
    kb_id = "YQHZ9UXRVU"
    start_ingestion(kb_id)
