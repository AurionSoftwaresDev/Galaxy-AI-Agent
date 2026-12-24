import os

from dotenv import load_dotenv

from source.config.RootPaths import ROOT_PATH
from source.config.serviceUrls import LOCAL_SERVER_URL_TEMPLATE
from source.security.credentialStore import load_credential_environment

### Load Variables From The .env File In The System Variable ###
load_dotenv(dotenv_path = ROOT_PATH / ".env")

load_credential_environment()

def getGeminiAPIKey() -> (str | None):
    
    return os.getenv(key = "GOOGLE_API_KEY") 

def getMistralAPIKey() -> (str | None):
    
    return os.getenv(key = "MISTRAL_API_KEY")

def getOpenAIAPIKey() -> (str | None):

    return os.getenv(key = "OPENAI_API_KEY")

def getGroqAPIKey() -> (str | None):

    return os.getenv(key = "GROQ_API_KEY")

def getDeepSeekAPIKey() -> (str | None):

    return os.getenv(key = "DEEPSEEK_API_KEY")

def getSMTPSenderEmail() -> (str | None):

    return os.getenv(key = "SMTP_SENDER_EMAIL")

def getSMTPPORT() -> (str | None):

    return os.getenv(key = "SMTP_PORT")

def getSMTPServerHost() -> (str | None):

    return os.getenv(key = "SMTP_SERVER_HOST")

def getSMTPSenderPassword() -> (str | None):

    return os.getenv(key = "SMTP_SENDER_PASSWORD")

def getAgentServerRunningPort() -> int:

    return int(os.getenv(key = "AGENT_SERVER_RUNNING_PORT")) if os.getenv(key = "AGENT_SERVER_RUNNING_PORT") != None else 8000

def getServerURL() -> str:

    return str(os.getenv(key = "SERVER_URL")) if os.getenv("SERVER_URL") != None else LOCAL_SERVER_URL_TEMPLATE.format(
        port = getAgentServerRunningPort()
    )
