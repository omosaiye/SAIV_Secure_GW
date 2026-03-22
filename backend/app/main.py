from fastapi import FastAPI

app = FastAPI(title="SAIV AI Security Gateway")

@app.get("/health")
def health():
    return {"status": "ok"}