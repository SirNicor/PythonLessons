import json

from app.redis_client import create_client


def main():
    client = create_client()
    pubsub = client.pubsub()
    pubsub.subscribe("cinema:events")
    print("Ожидание событий cinema:events (Ctrl+C для выхода)")
    try:
        for message in pubsub.listen():
            if message["type"] == "message":
                payload = json.loads(message["data"])
                print(f"Событие: {payload['event']} | фильм: {payload.get('title')} | id: {payload.get('movie_id')}")
    except KeyboardInterrupt:
        pass
    finally:
        pubsub.close()


if __name__ == "__main__":
    main()