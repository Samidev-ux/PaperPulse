import { request } from "./client";
import type { Message, Session } from "./types";

export function login(email: string, password: string): Promise<Session> {
  return request("/api/auth/login", { method: "POST", body: { email, password } });
}

export function register(username: string, email: string, password: string): Promise<Message> {
  return request("/api/auth/register", { method: "POST", body: { username, email, password } });
}

export function sendEmailCode(): Promise<Message> {
  return request("/api/auth/email/code", { method: "POST" });
}

export function verifyEmail(code: string): Promise<Message> {
  return request("/api/auth/email/verify", { method: "POST", body: { code } });
}
