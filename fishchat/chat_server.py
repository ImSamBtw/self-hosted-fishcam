#!/usr/bin/env python3
import asyncio
import json
from datetime import datetime

import websockets

HOST = "127.0.0.1"
PORT = 8765

clients = set()
client_names = {}
available_numbers = []
next_number = 1
recent_messages = []
MAX_RECENT_MESSAGES = 50


def now_str():
    return datetime.now().strftime("%I:%M %p").lstrip("0")


def allocate_guest_name():
    global next_number
    if available_numbers:
        number = min(available_numbers)
        available_numbers.remove(number)
    else:
        number = next_number
        next_number += 1
    return "guest{0}".format(number), number


def release_guest_name(name):
    if not name:
        return
    if name.startswith("guest"):
        try:
            number = int(name.replace("guest", ""))
            if number not in available_numbers:
                available_numbers.append(number)
        except Exception:
            pass


async def broadcast(payload):
    dead = []
    message = json.dumps(payload)
    for ws in clients.copy():
        try:
            await ws.send(message)
        except Exception:
            dead.append(ws)

    for ws in dead:
        try:
            clients.remove(ws)
        except Exception:
            pass
        old_name = client_names.pop(ws, None)
        release_guest_name(old_name)


async def handler(websocket, path):
    guest_name, guest_number = allocate_guest_name()
    clients.add(websocket)
    client_names[websocket] = guest_name

    welcome_payload = {
        "type": "welcome",
        "name": guest_name,
        "timestamp": now_str(),
        "recent_messages": recent_messages
    }
    await websocket.send(json.dumps(welcome_payload))

    join_payload = {
        "type": "system",
        "timestamp": now_str(),
        "text": "{0} joined the chat".format(guest_name)
    }
    await broadcast(join_payload)

    try:
        async for raw_message in websocket:
            try:
                data = json.loads(raw_message)
            except Exception:
                continue

            if data.get("type") != "message":
                continue

            text = data.get("text", "").strip()

            if not text:
                continue

            if len(text) > 300:
                text = text[:300]

            payload = {
                "type": "message",
                "name": guest_name,
                "timestamp": now_str(),
                "text": text
            }

            recent_messages.append(payload)
            if len(recent_messages) > MAX_RECENT_MESSAGES:
                del recent_messages[0]

            await broadcast(payload)

    except Exception:
        pass
    finally:
        try:
            clients.remove(websocket)
        except Exception:
            pass

        old_name = client_names.pop(websocket, None)
        release_guest_name(old_name)

        if old_name:
            leave_payload = {
                "type": "system",
                "timestamp": now_str(),
                "text": "{0} left the chat".format(old_name)
            }
            await broadcast(leave_payload)


async def main():
    server = await websockets.serve(
        handler,
        HOST,
        PORT,
        ping_interval=20,
        ping_timeout=20
    )
    print("Fish chat server listening on ws://{0}:{1}".format(HOST, PORT))
    await server.wait_closed()


if __name__ == "__main__":
    loop = asyncio.get_event_loop()
    loop.run_until_complete(main())
    loop.run_forever()
