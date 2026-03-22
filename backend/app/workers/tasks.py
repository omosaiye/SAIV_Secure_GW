import dramatiq


@dramatiq.actor
def ping() -> str:
    print("worker ping received")
    return "pong"