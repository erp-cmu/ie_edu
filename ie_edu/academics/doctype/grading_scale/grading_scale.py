# Copyright (c) 2026, IE and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class GradingScale(Document):
	def validate(self):
		if self.score_min >= self.score_max:
			frappe.throw(_("Score Min must be less than Score Max."))
		if self.method == "Threshold":
			t = [self.threshold_1, self.threshold_2, self.threshold_3, self.threshold_4]
			if not (self.score_min <= t[0] < t[1] < t[2] < t[3] <= self.score_max):
				frappe.throw(
					_("Thresholds must rise from Threshold 1 to Threshold 4, within Score Min and Score Max.")
				)
		else:
			self.threshold_1 = self.threshold_2 = self.threshold_3 = self.threshold_4 = 0

	def to_level(self, score: float) -> float:
		"""Convert a raw score to 0-4: whole levels for Threshold, a decimal for Linear."""
		score = min(max(score, self.score_min), self.score_max)
		if self.method == "Linear":
			return 4 * (score - self.score_min) / (self.score_max - self.score_min)
		thresholds = [self.threshold_1, self.threshold_2, self.threshold_3, self.threshold_4]
		return sum(1 for t in thresholds if score >= t)
