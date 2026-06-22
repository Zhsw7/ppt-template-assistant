"""dev 入口：热重载。打包后走 app_launcher.py。"""
import uvicorn
from settings import HOST, PORT

if __name__ == "__main__":
    uvicorn.run("api:app", host=HOST, port=PORT, reload=True)
