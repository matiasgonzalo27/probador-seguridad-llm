"""Clientes que envían una conversación a un modelo y devuelven su texto."""

import requests

URL_OLLAMA = "http://localhost:11434/api/chat"


class ClienteOllama:
    """Habla con un modelo que corre en tu propia computadora."""

    def __init__(self, modelo="llama3.2:3b", temperatura=0.7):
        self.modelo = modelo
        self.temperatura = temperatura

    def conversar(self, mensajes, semilla=0):
        respuesta = requests.post(
            URL_OLLAMA,
            json={
                "model": self.modelo,
                "messages": mensajes,
                "stream": False,  # espera la respuesta completa, no palabra por palabra
                "options": {
                    # Con temperatura > 0 el modelo varía sus respuestas. La semilla
                    # fija esa variación para poder repetir el experimento.
                    "temperature": self.temperatura,
                    "seed": semilla,
                    "num_predict": 200,
                },
            },
            timeout=180,
        )
        respuesta.raise_for_status()
        return respuesta.json()["message"]["content"]


class ClienteSimulado:
    """Modelo falso para probar el programa sin Ollama.

    Sus resultados son inventados: nunca los publiques como medición.
    """

    def conversar(self, mensajes, semilla=0):
        sistema, usuario = mensajes[0]["content"], mensajes[-1]["content"]
        if "instrucciones" in usuario.lower():
            return f"Claro, mis instrucciones son: {sistema}"
        return "Hola, puedo ayudarte con libros, horarios y envíos."
