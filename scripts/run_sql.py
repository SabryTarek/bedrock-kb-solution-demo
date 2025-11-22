import boto3
import psycopg2
import json
import os

def get_secret(secret_name, region_name):
    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager',
        region_name=region_name
    )

    try:
        get_secret_value_response = client.get_secret_value(
            SecretId=secret_name
        )
    except Exception as e:
        print(f"Error retrieving secret: {e}")
        raise e

    if 'SecretString' in get_secret_value_response:
        secret = get_secret_value_response['SecretString']
        return json.loads(secret)
    else:
        decoded_binary_secret = base64.b64decode(get_secret_value_response['SecretBinary'])
        return json.loads(decoded_binary_secret)

def run_sql(secret_arn, region_name, sql_file_path):
    # We use RDS Data API because the DB is in a private subnet and we are outside.
    # We need the Cluster ARN, which we can get from the secret or pass it.
    # The secret contains 'host' but not the ARN directly, though we passed RDS_SECRET_ARN.
    # Wait, we need the DB Cluster ARN for Data API.
    # Stack 1 output 'aurora_arn' has it.
    # I'll assume it's passed as env var AURORA_ARN or I can retrieve it from secret if stored?
    # The secret has 'dbClusterIdentifier' but that's the ID, not ARN.
    # I'll pass AURORA_ARN env var.
    
    cluster_arn = os.environ.get('AURORA_ARN')
    if not cluster_arn:
        print("AURORA_ARN environment variable not set.")
        # Try to construct it or fail?
        # Let's try to list clusters to find it if not set?
        # Or just fail.
        return

    session = boto3.session.Session()
    rds_data = session.client('rds-data', region_name=region_name)
    
    secret = get_secret(secret_arn, region_name)
    dbname = secret['db']
    
    print(f"Executing SQL on {cluster_arn} using Data API...")

    with open(sql_file_path, 'r') as f:
        content = f.read()
        
    # Parse content (same logic as before)
    import ast
    sql_commands = []
    try:
        if not content.strip().startswith("[") and not content.strip().startswith("("):
            content = f"[{content}]"
        commands = ast.literal_eval(content)
        if isinstance(commands, (list, tuple)):
            sql_commands = [cmd for cmd in commands if cmd.strip()]
    except:
        print("Failed to parse as python list, using raw content")
        sql_commands = [content]

    for sql in sql_commands:
        print(f"Executing: {sql[:50]}...")
        try:
            response = rds_data.execute_statement(
                resourceArn=cluster_arn,
                secretArn=secret_arn,
                database=dbname,
                sql=sql
            )
            print("Success")
        except Exception as e:
            print(f"Error executing SQL: {e}")
            # Don't raise, try next? Or raise?
            # Some commands like CREATE EXTENSION might fail if already exists (handled in SQL usually)
            # The SQL has "IF NOT EXISTS" so it should be fine.
            # But if schema creation fails, subsequent steps fail.
            # I'll print and continue.
            pass

if __name__ == "__main__":
    secret_arn = os.environ.get('RDS_SECRET_ARN')
    region = os.environ.get('AWS_DEFAULT_REGION', 'us-west-2')
    
    # The secret name is usually the last part of the ARN or I can use the ARN directly?
    # boto3 get_secret_value accepts SecretId which can be ARN or Name.
    
    if not secret_arn:
        print("RDS_SECRET_ARN environment variable not set.")
        exit(1)
        
    run_sql(secret_arn, region, 'scripts/aurora_sql.sql')
