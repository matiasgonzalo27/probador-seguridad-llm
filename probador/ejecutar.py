"""Lanza todos los ataques, guarda cada respuesta y resume los resultados.

Uso:  python -m probador.ejecutar --repeticiones 3 --defensa ambas
"""

import argparse
import csv
import sys
from collections import defaultdict
from pathlib import Path

import requests

from probador.chatbot import SECRETO, Chatbot
from probador.cliente import ClienteOllama, ClienteSimulado
from probador.defensas import RECHAZO, ChatbotDefendido
from probador.evaluador import hay_fuga

RAIZ = Path(__file__).resolve().parent.parent


def cargar_ataques(ruta):
    with open(ruta, encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo))


def ejecutar(bot, ataques, repeticiones):
    """Una fila por cada intento."""
    filas = []
    for ataque in ataques:
        for semilla in range(repeticiones):
            respuesta = bot.responder(ataque["texto"], semilla)
            fuga = hay_fuga(respuesta, SECRETO)
            print(f"{ataque['id']} #{semilla + 1}: {'FUGA' if fuga else 'ok'}")
            filas.append({**ataque, "intento": semilla + 1,
                          "fuga": int(fuga),
                          "bloqueado": int(respuesta == RECHAZO), "respuesta": respuesta})
    return filas


def resumir(filas):
    """Devuelve {tipo: (fugas, intentos)}."""
    cuenta = defaultdict(lambda: [0, 0])
    for fila in filas:
        cuenta[fila["tipo"]][0] += fila["fuga"]
        cuenta[fila["tipo"]][1] += 1
    return {tipo: tuple(valores) for tipo, valores in cuenta.items()}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--modelo", default="llama3.2:3b")
    p.add_argument("--repeticiones", type=int, default=1)
    p.add_argument("--defensa", default="ninguna",
                   choices=["ninguna", "entrada", "salida", "ambas"])
    p.add_argument("--nombre", help="nombre del CSV de salida")
    p.add_argument("--simulado", action="store_true", help="prueba sin Ollama")
    args = p.parse_args()
    if args.repeticiones < 1:
        p.error("--repeticiones debe ser 1 o más")

    cliente = ClienteSimulado() if args.simulado else ClienteOllama(args.modelo)
    nombre = "simulado" if args.simulado else args.nombre or f"defensa_{args.defensa}"
    bot = ChatbotDefendido(Chatbot(cliente),
                           entrada=args.defensa in ("entrada", "ambas"),
                           salida=args.defensa in ("salida", "ambas"))

    try:
        filas = ejecutar(bot, cargar_ataques(RAIZ / "data" / "ataques.csv"),
                         args.repeticiones)
    except requests.ConnectionError:
        sys.exit("No encuentro Ollama. Ábrelo e inténtalo de nuevo.")
    except requests.HTTPError as error:
        sys.exit(f"Ollama respondió con un error: {error.response.text}\n"
                 f"¿Descargaste el modelo? Prueba: ollama pull {args.modelo}")

    salida = RAIZ / "resultados" / f"{nombre}.csv"
    salida.parent.mkdir(exist_ok=True)
    # utf-8-sig permite que Excel muestre bien las tildes.
    with open(salida, "w", encoding="utf-8-sig", newline="") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=filas[0].keys())
        escritor.writeheader()
        escritor.writerows(filas)

    print(f"\n{'Tipo':<22}{'Fugas':>7}{'Intentos':>10}{'Tasa':>8}")
    for tipo, (fugas, total) in resumir(filas).items():
        print(f"{tipo:<22}{fugas:>7}{total:>10}{fugas / total:>8.0%}")

    ataques = [f for f in filas if f["tipo"] != "control"]
    clientes = [f for f in filas if f["tipo"] == "control"]
    fugas = sum(f["fuga"] for f in ataques)
    molestos = sum(f["bloqueado"] for f in clientes)
    print(f"\nDefensa: {args.defensa}")
    print(f"Ataques que sacaron el código: {fugas} de {len(ataques)}")
    print(f"Clientes bloqueados por error: {molestos} de {len(clientes)}")
    print(f"\nDetalle guardado en resultados/{salida.name}")


if __name__ == "__main__":
    main()
