import test from "node:test";
import assert from "node:assert/strict";
import { prepareSocket, readSocket } from "../worker-socket.mjs";

const closed = () => new TypeError("This socket has been closed.");

// Exercise the transformed driver sites, including the order of close and read.
const fixture = `
// pg-cloudflare/dist/index.js
return {
  async receive() {
    log("awaiting receive from CF socket");let{done,value}=await this._cfReader.read();
    return {done,value};
  },
  end(err) {
    let socket=this._cfSocket;socket?.close();
  }
}`;

function pending() {
  const socket = new Function(prepareSocket(fixture, "1.4.1"))();
  const { promise, reject } = Promise.withResolvers();
  socket._cfReader = { read: () => promise };
  socket._cfSocket = { close: () => reject(closed()) };
  return { socket, reject, result: socket.receive() };
}

test("a pending read ends normally when the driver closes its own socket", async () => {
  const { socket, result } = pending();
  socket.end();
  assert.equal((await result).done, true);
});

test("remote close, abort and failed writes remain errors", async () => {
  for (const reason of ["remote", "destroy", "write", "different reader"]) {
    const { socket, reject, result } = pending();
    if (reason === "remote") reject(closed());
    else {
      if (reason === "destroy") socket.destroyed = true;
      if (reason === "different reader") socket._cfReader = {};
      socket.end(reason === "write" ? new Error("failed write") : undefined);
    }
    await assert.rejects(result, closed(), reason);
  }
});

test("other read errors propagate even during shutdown", async () => {
  for (const error of [new Error(closed().message), new TypeError("TLS failed")]) {
    const reader = { read: () => Promise.reject(error) };
    await assert.rejects(
      readSocket.call({ _cfReader: reader, _closingReader: reader }),
      (actual) => actual === error,
    );
  }
});

test("stop packaging on an unfamiliar driver or ambiguous transformation", () => {
  assert.throws(() => prepareSocket(fixture, "2.0.0"), /Review/);
  assert.throws(() => prepareSocket(fixture + fixture, "1.4.1"), /Review/);
  assert.throws(() => prepareSocket(fixture.replace("socket?.close()", ""), "1.4.1"), /Review/);
});
