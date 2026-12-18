// workerd rejects a pending read when pg-cloudflare closes its own socket.
// Only that reader may treat the local shutdown as EOF. Keep the TLS
// handshake, remote disconnects and socket.close() errors on pg's error path.
export async function readSocket() {
  const reader = this._cfReader;
  try {
    return await reader.read();
  } catch (error) {
    if (
      this._closingReader === reader &&
      error instanceof TypeError &&
      error.message === "This socket has been closed."
    ) {
      return { done: true };
    }
    throw error;
  }
}

// OpenNext bundles pg-cloudflare into the server handler before Wrangler
// runs. Apply the compatibility fix there, leaving installed packages alone.
export function prepareSocket(source, version) {
  const read = 'log("awaiting receive from CF socket");let{done,value}=await this._cfReader.read()';
  const close = 'let socket=this._cfSocket;socket?.close()';
  if (
    version !== "1.4.1" ||
    source.split(read).length !== 2 ||
    source.split(close).length !== 2 ||
    !source.includes("pg-cloudflare/dist/index.js")
  ) {
    throw Error("Review pg-cloudflare shutdown handling after the adapter or driver change");
  }
  return source
    .replace(read, () => `let{done,value}=await (${readSocket}).call(this)`)
    .replace(close, 'let socket=this._cfSocket;if(socket&&!err&&!this.destroyed)this._closingReader=this._cfReader;socket?.close()');
}
