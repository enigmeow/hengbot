"""Runs on the dog inside an SSH login: joins that login to the helper's private socket."""
import os
import socket
import sys
import threading


def main(path="/run/sirius-helper/helper.sock"):
    link = socket.socket(socket.AF_UNIX)
    link.connect(path)

    def inward():
        while data := os.read(0, 65536):
            link.sendall(data)
        link.shutdown(socket.SHUT_WR)

    threading.Thread(target=inward, daemon=True).start()
    while data := link.recv(65536):
        os.write(1, data)


if __name__ == "__main__":
    main(*sys.argv[1:])
