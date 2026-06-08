from dotenv import load_dotenv
from fastapi import FastAPI

from app.api.route.v1.blog_router import router as blog_v1_router

load_dotenv()

app = FastAPI(title="Claude Basic Practice API")

app.include_router(blog_v1_router, prefix="/api/v1")


@app.get("/health")
def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
