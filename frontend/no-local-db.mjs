// Workers must never serve the development database or bundled test fixtures.
export class PGlite {
  constructor() {
    throw Error("Hosted PostgreSQL is required");
  }
}
