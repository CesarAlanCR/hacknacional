from fastapi import FastAPI

app = FastAPI()

@app.get("/")
def read_root():
    return {"modulo": "Este modulo esta funcionando correctamente"}
