/** Shapes of the server's JSON. They mirror server/api/schemas and server/domain/enums. */

export type Role = "ADMIN" | "USER";

export interface Session {
  token: string;
  role: Role;
  username: string;
}

export interface Message {
  message: string;
}
