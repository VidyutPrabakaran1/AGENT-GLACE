## LIBRARIES

import os
import requests
import ollama

## SETTINGS

# This file is the only place that talks to the model server.
# Right now the server is Ollama. Later we can add other
# OpenAI-compatible servers in this file without touching main.py.

PROVIDER_NAME = "Ollama"
PROVIDER_HOST = "http://127.0.0.1:11434"

# OLLAMA_KEEP_ALIVE comes from the environment as text, so "-1" must become
# the number -1. Values like "10m" stay text because Ollama accepts durations.

keep_alive_text = os.environ.get('OLLAMA_KEEP_ALIVE', '-1')
try:
    KEEP_ALIVE = int(keep_alive_text)
except ValueError:
    KEEP_ALIVE = keep_alive_text

client = ollama.Client(host=PROVIDER_HOST)

## ERRORS

# The rest of the app only sees ProviderError, so main.py does not need
# to know which server was used or which library raised the error.

class ProviderError(Exception):
    pass

## STREAM

# Ollama returns a stream (generator). We wrap it so that:
# - server errors become ProviderError
# - close() still works (Ctrl + C uses it to stop the response)

class ChatStream:
    def __init__(self, stream):
        self.stream = stream

    def __iter__(self):
        try:
            for chunk in self.stream:
                yield chunk
        except Exception as e:
            raise ProviderError(e)

    def close(self):
        self.stream.close()

## FUNCTIONS

def check_available():
    try:
        response = requests.get(PROVIDER_HOST, timeout=5)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False

def chat(**kwargs):
    kwargs.setdefault('keep_alive', KEEP_ALIVE)

    try:
        if kwargs.get('stream', True):
            return ChatStream(client.chat(**kwargs))
        return client.chat(**kwargs)
    except Exception as e:
        raise ProviderError(e)

def list_models():
    try:
        response = client.list()
    except Exception as e:
        raise ProviderError(e)

    model_names = []
    for model in response.get('models', []):
        if model.get('model'):
            model_names.append(model.get('model'))

    return model_names

def list_running():
    try:
        response = client.ps()
    except Exception as e:
        raise ProviderError(e)

    running_names = []
    for model in response.get('models', []):
        if model.get('name'):
            running_names.append(model.get('name'))

    return running_names
