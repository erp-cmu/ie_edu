import { QueryClient } from "@tanstack/vue-query";
import { ApiError } from "./api";

export const queryClient = new QueryClient({
	defaultOptions: {
		queries: {
			// a bad or expired link will not get better by retrying
			retry: (count, error) => !(error instanceof ApiError && error.status < 500) && count < 2,
			refetchOnWindowFocus: false,
			staleTime: 30_000,
		},
	},
});
