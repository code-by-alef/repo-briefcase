import argparse
import socket
import threading
import webbrowser

import httpx
import uvicorn


def run(*, check: bool) -> int:
    stop = threading.Event()
    check_passed = False
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        address = f"http://127.0.0.1:{port}/"
        server = uvicorn.Server(uvicorn.Config("repobriefcase.app:app", host="127.0.0.1", port=port))

        def on_start() -> None:
            nonlocal check_passed
            while not server.started:
                if stop.wait(0.05):
                    return
            if not check:
                print(f"RepoBriefcase: {address} (Ctrl+C to stop)", flush=True)
                webbrowser.open(address)
                return
            try:
                response = httpx.get(address, timeout=5, trust_env=False)
                check_passed = response.status_code == 200 and "RepoBriefcase" in response.text
                if check_passed:
                    print("RepoBriefcase launcher check passed.", flush=True)
            except httpx.RequestError as error:
                print(f"RepoBriefcase launcher check failed: {error}", flush=True)
            finally:
                server.should_exit = True

        worker = threading.Thread(target=on_start, daemon=True)
        worker.start()
        try:
            server.run(sockets=[listener])
        except KeyboardInterrupt:
            return int(check)
        finally:
            stop.set()
            if check:
                worker.join(timeout=6)
    return int(not server.started or (check and not check_passed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Start RepoBriefcase locally.")
    parser.add_argument("--check", action="store_true", help="Verify startup without opening a browser")
    raise SystemExit(run(check=parser.parse_args().check))
