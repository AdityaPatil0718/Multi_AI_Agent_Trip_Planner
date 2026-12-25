from dotenv import load_dotenv

load_dotenv(override=True)

from langsmith import Client

client = Client()

try:
    print("Testing LangSmith connection...")

    projects = list(client.list_projects(limit=5))

    print("LangSmith connection successful!")

    for project in projects:
        print("Project:", project.name)

except Exception as error:
    print("LangSmith connection failed!")
    print(type(error).__name__, str(error))