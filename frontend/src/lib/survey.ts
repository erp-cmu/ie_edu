import { z } from "zod";
import { call } from "./api";

export type SurveyQuestion = { no: number; question_th: string | null; question_en: string | null };

export type Survey =
	| { answered: true }
	| {
			answered?: false;
			title_th: string | null;
			title_en: string | null;
			intro: string | null;
			scale_min: number;
			scale_max: number;
			academic_year: string;
			student_name: string | null;
			questions: SurveyQuestion[];
	  };

export type OpenSurvey = Exclude<Survey, { answered: true }>;

export const getSurvey = (token: string) => call<Survey>("ie_edu.tabee.survey.get_survey", { token });

export const submitSurvey = (token: string, scores: Record<number, number>) =>
	call<{ ok: boolean }>("ie_edu.tabee.survey.submit_survey", { token, scores }, { post: true });

/** Every question answered with a whole number on the instrument's scale. */
export function answersSchema(survey: OpenSurvey) {
	const score = z.number().int().min(survey.scale_min).max(survey.scale_max);
	return z.object(Object.fromEntries(survey.questions.map((q) => [String(q.no), score])));
}
