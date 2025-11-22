import boto3
import os

def list_versions():
    session = boto3.session.Session()
    client = session.client('rds', region_name=os.environ.get('AWS_DEFAULT_REGION', 'us-west-2'))
    
    try:
        response = client.describe_db_engine_versions(
            Engine='aurora-postgresql',
            DefaultOnly=False
        )
        versions = [v['EngineVersion'] for v in response['DBEngineVersions']]
        print("Available versions:")
        for v in sorted(versions):
            print(v)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    list_versions()
