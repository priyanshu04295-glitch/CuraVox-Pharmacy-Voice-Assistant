import asyncio
import base64
import json
import websockets
import os
from dotenv import load_dotenv
from pharmacy_functions import FUNCTION_MAP

load_dotenv()


# =========================
# DEEPGRAM CONNECTION
# =========================

def sts_connect():
    api_key = os.getenv("DEEPGRAM_API_KEY")

    if not api_key:
        raise Exception("DEEPGRAM_API_KEY not found")

    return websockets.connect(
        "wss://agent.deepgram.com/v1/agent/converse",
        subprotocols=["token", api_key]
    )


def load_config():
    with open("config.json", "r") as f:
        return json.load(f)


# =========================
# FUNCTION CALLING
# =========================

def execute_function_call(func_name, arguments):
    if func_name in FUNCTION_MAP:
        result = FUNCTION_MAP[func_name](**arguments)
        print(f"Function result: {result}")
        return result

    return {"error": f"Unknown function: {func_name}"}


def create_function_call_response(func_id, func_name, result):
    return {
        "type": "FunctionCallResponse",
        "id": func_id,
        "name": func_name,
        "content": json.dumps(result)
    }


async def handle_function_call_request(decoded, sts_ws):
    for function_call in decoded.get("functions", []):

        func_name = function_call.get("name")
        func_id = function_call.get("id")

        try:
            arguments = function_call.get("arguments", {})

            # Arguments may arrive as a dictionary or JSON string
            if isinstance(arguments, str):
                arguments = json.loads(arguments)

            print(f"Function call: {func_name}")
            print(f"Arguments: {arguments}")

            result = execute_function_call(func_name, arguments)

        except Exception as e:
            print(f"Function error: {e}")
            result = {"error": str(e)}

        response = create_function_call_response(
            func_id,
            func_name,
            result
        )

        await sts_ws.send(json.dumps(response))

        print(f"Function response sent: {response}")


# =========================
# BARGE-IN HANDLING
# =========================

async def handle_barge_in(decoded, twilio_ws, streamsid):

    if decoded.get("type") == "UserStartedSpeaking":

        clear_message = {
            "event": "clear",
            "streamSid": streamsid
        }

        await twilio_ws.send(json.dumps(clear_message))

        print("Barge-in detected: audio cleared")


# =========================
# DEEPGRAM MESSAGE HANDLER
# =========================

async def handle_text_message(decoded, twilio_ws, sts_ws, streamsid):

    message_type = decoded.get("type")

    print(f"Deepgram event: {message_type}")

    await handle_barge_in(decoded, twilio_ws, streamsid)

    if message_type == "FunctionCallRequest":
        await handle_function_call_request(decoded, sts_ws)

    elif message_type == "Error":
        print("DEEPGRAM ERROR:", decoded)

    elif message_type == "Warning":
        print("DEEPGRAM WARNING:", decoded)


# =========================
# AUDIO SENDER
# =========================

async def sts_sender(sts_ws, audio_queue):

    print("sts_sender started")

    while True:
        chunk = await audio_queue.get()

        await sts_ws.send(chunk)


# =========================
# AUDIO RECEIVER
# =========================

async def sts_receiver(sts_ws, twilio_ws, streamsid_queue):

    print("sts_receiver started")

    streamsid = await streamsid_queue.get()

    async for message in sts_ws:

        # Text messages from Deepgram
        if isinstance(message, str):

            print(message)

            decoded = json.loads(message)

            await handle_text_message(
                decoded,
                twilio_ws,
                sts_ws,
                streamsid
            )

            continue

        # Binary audio from Deepgram
        raw_mulaw = message

        media_message = {
            "event": "media",
            "streamSid": streamsid,
            "media": {
                "payload": base64.b64encode(raw_mulaw).decode("ascii")
            }
        }

        await twilio_ws.send(json.dumps(media_message))


# =========================
# TWILIO AUDIO RECEIVER
# =========================

async def twilio_receiver(twilio_ws, audio_queue, streamsid_queue):

    BUFFER_SIZE = 20 * 160

    inbuffer = bytearray()

    async for message in twilio_ws:

        try:

            data = json.loads(message)

            event = data.get("event")

            # Connection established
            if event == "connected":
                print("Twilio connected")
                continue

            # Stream started
            elif event == "start":

                print("Twilio stream started")

                streamsid = data["start"]["streamSid"]

                streamsid_queue.put_nowait(streamsid)

            # Incoming audio
            elif event == "media":

                media = data["media"]

                chunk = base64.b64decode(media["payload"])

                if media.get("track") == "inbound":
                    inbuffer.extend(chunk)

            # Stream stopped
            elif event == "stop":

                print("Twilio stream stopped")
                break

            # Send audio in fixed-size chunks
            while len(inbuffer) >= BUFFER_SIZE:

                chunk = inbuffer[:BUFFER_SIZE]

                audio_queue.put_nowait(chunk)

                inbuffer = inbuffer[BUFFER_SIZE:]

        except Exception as e:

            print(f"Twilio receiver error: {e}")
            break


# =========================
# MAIN TWILIO HANDLER
# =========================

async def twilio_handler(twilio_ws):

    audio_queue = asyncio.Queue()

    streamsid_queue = asyncio.Queue()

    try:

        async with sts_connect() as sts_ws:

            # -------------------------
            # 1. RECEIVE WELCOME
            # -------------------------

            welcome = await sts_ws.recv()

            print("Deepgram Welcome:", welcome)

            welcome_data = json.loads(welcome)

            if welcome_data.get("type") != "Welcome":

                raise Exception(
                    "Expected Welcome message from Deepgram"
                )

            print("Deepgram connection established")

            # -------------------------
            # 2. SEND SETTINGS
            # -------------------------

            config_message = load_config()

            await sts_ws.send(json.dumps(config_message))

            print("Settings sent to Deepgram")

            # -------------------------
            # 3. WAIT FOR SETTINGS APPLIED
            # -------------------------

            response = await sts_ws.recv()

            print("Deepgram response:", response)

            response_data = json.loads(response)

            if response_data.get("type") != "SettingsApplied":

                raise Exception(
                    f"Settings not applied: {response_data}"
                )

            print("Deepgram SettingsApplied!")
            print("Voice Agent is ready!")

            # -------------------------
            # 4. START AUDIO TASKS
            # -------------------------

            tasks = [

                asyncio.create_task(
                    sts_sender(sts_ws, audio_queue)
                ),

                asyncio.create_task(
                    sts_receiver(
                        sts_ws,
                        twilio_ws,
                        streamsid_queue
                    )
                ),

                asyncio.create_task(
                    twilio_receiver(
                        twilio_ws,
                        audio_queue,
                        streamsid_queue
                    )
                )

            ]

            try:

                await asyncio.wait(
                    tasks,
                    return_when=asyncio.FIRST_COMPLETED
                )

            finally:

                for task in tasks:
                    task.cancel()

                await asyncio.gather(
                    *tasks,
                    return_exceptions=True
                )

    except Exception as e:

        print(f"Twilio handler error: {e}")

    finally:

        try:
            await twilio_ws.close()

        except Exception:
            pass


# =========================
# START SERVER
# =========================

async def main():

    server = await websockets.serve(
        twilio_handler,
        "0.0.0.0",
        5000
    )

    print("Started server.")

    await server.wait_closed()


# =========================
# ENTRY POINT
# =========================

if __name__ == "__main__":

    asyncio.run(main())