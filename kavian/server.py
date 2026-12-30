import os

import uvicorn

if __name__ == "__main__":
    os.umask(0o077)
    uvicorn.run(
        "kavian.main:app",
        host="127.0.0.1",
        port=int(os.getenv("KAVIAN_PORT", "8292")),
        access_log=False,
        proxy_headers=True,
        forwarded_allow_ips="127.0.0.1",
        server_header=False,
        workers=1,
    )
