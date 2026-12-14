// Calls to Frappe whitelisted methods. Guest pages pass their link token as an argument; the server checks
// it on every call. Errors come back as ApiError with Frappe's message.

export class ApiError extends Error {
	constructor(
		message: string,
		readonly status: number,
		readonly type?: string,
	) {
		super(message);
	}
}

type Args = Record<string, unknown>;

function encode(args: Args): URLSearchParams {
	const params = new URLSearchParams();
	for (const [key, value] of Object.entries(args)) {
		if (value === undefined || value === null) continue;
		params.set(key, typeof value === "object" ? JSON.stringify(value) : String(value));
	}
	return params;
}

function csrfToken(): string | undefined {
	const token = window.csrf_token;
	return token && !token.startsWith("{{") ? token : undefined;
}

function plain(html: string): string {
	const el = document.createElement("div");
	el.innerHTML = html;
	return (el.textContent ?? "").trim();
}

function errorMessage(body: any, status: number): { message: string; type?: string } {
	const type: string | undefined = body?.exc_type;
	try {
		const messages: string[] = JSON.parse(body?._server_messages ?? "[]");
		const texts = messages.map((m) => plain(JSON.parse(m).message ?? "")).filter(Boolean);
		if (texts.length) return { message: texts.join("\n"), type };
	} catch {
		// fall through
	}
	if (typeof body?.exception === "string") {
		return { message: plain(body.exception.replace(/^[\w.]+:\s*/, "")), type };
	}
	if (status === 429) return { message: "Too many requests. Please wait a moment and try again.", type };
	return { message: `Request failed (${status}).`, type };
}

export async function call<T>(method: string, args: Args = {}, { post = false } = {}): Promise<T> {
	const url = `/api/method/${method}`;
	const headers: Record<string, string> = { Accept: "application/json" };
	let response: Response;
	if (post) {
		headers["Content-Type"] = "application/json";
		const token = csrfToken();
		if (token) headers["X-Frappe-CSRF-Token"] = token;
		response = await fetch(url, { method: "POST", headers, body: JSON.stringify(args) });
	} else {
		const query = encode(args).toString();
		response = await fetch(query ? `${url}?${query}` : url, { headers });
	}
	let body: any = null;
	try {
		body = await response.json();
	} catch {
		// non-JSON error page
	}
	if (!response.ok) {
		const { message, type } = errorMessage(body, response.status);
		throw new ApiError(message, response.status, type);
	}
	return body?.message as T;
}
