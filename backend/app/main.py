from fastapi import FastAPI
app=FastAPI(title="SupportFlow • fictional demo")

@app.get("/health")
def health():
    return {"status":"ok"}
