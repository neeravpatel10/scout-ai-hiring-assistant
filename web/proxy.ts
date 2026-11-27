import { NextResponse, type NextRequest } from "next/server";

// An optimistic check before a page renders (Next.js 16 Proxy, formerly Middleware): no session cookie -> /login.
// The real check is the API's (every call needs a valid session); an expired cookie is caught by lib/api.ts (401).
export function proxy(request: NextRequest) {
  if (request.cookies.has("scout_session")) return NextResponse.next();
  const login = new URL("/login", request.url);
  login.searchParams.set("next", request.nextUrl.pathname);
  return NextResponse.redirect(login);
}

export const config = {
  // every page except the login page, the API (rewritten to FastAPI) and Next's own files
  matcher: ["/((?!login|api|_next/static|_next/image|favicon.ico).*)"],
};
