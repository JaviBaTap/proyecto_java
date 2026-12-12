
import json
import os
import urllib.request
import urllib.error

BASE_URL = os.environ.get("RUTALIMPIA_API_URL", "").rstrip("/")
LAMBDA_SECRET = os.environ.get("RUTALIMPIA_LAMBDA_SECRET", "")


def lambda_handler(event, context):
    records = event.get("Records", [])
    fallidos = []

    if not BASE_URL or not LAMBDA_SECRET:
        raise RuntimeError("Faltan RUTALIMPIA_API_URL o RUTALIMPIA_LAMBDA_SECRET")

    print(f"Mensajes recibidos desde SQS: {len(records)}")

    for record in records:
        message_id = record.get("messageId", "desconocido")

        try:
            body = record.get("body", "").strip()

            try:
                payload = json.loads(body)
                solicitud_id = payload.get("solicitudId") or payload.get("id")
            except json.JSONDecodeError:
                solicitud_id = body

            solicitud_id = int(solicitud_id)

            if solicitud_id <= 0:
                raise ValueError("El ID de solicitud debe ser positivo")

            url = (
                f"{BASE_URL}/api/solicitudes/"
                f"interno/{solicitud_id}/procesar-asignacion"
            )

            request = urllib.request.Request(
                url,
                method="POST",
                headers={
                    "Content-Type": "application/json",
                    "X-Lambda-Token": LAMBDA_SECRET
                }
            )

            with urllib.request.urlopen(request, timeout=20) as response:
                response_body = response.read().decode("utf-8")
                print(
                    f"Solicitud {solicitud_id} procesada. "
                    f"HTTP {response.status}: {response_body}"
                )

        except (ValueError, TypeError) as error:
            print(f"Mensaje inválido {message_id}: {error}")
            fallidos.append({"itemIdentifier": message_id})

        except urllib.error.HTTPError as error:
            print(
                f"Error HTTP para mensaje {message_id}: "
                f"{error.code} - {error.reason}"
            )
            fallidos.append({"itemIdentifier": message_id})

        except urllib.error.URLError as error:
            print(f"Error de conexión para mensaje {message_id}: {error.reason}")
            fallidos.append({"itemIdentifier": message_id})

        except Exception as error:
            print(f"Error inesperado en mensaje {message_id}: {error}")
            fallidos.append({"itemIdentifier": message_id})

    return {"batchItemFailures": fallidos}
