<script setup lang="ts">
import { t } from "@/lib/i18n";
</script>

<template>
	<div class="card bg-base-100 shadow-sm">
		<div class="card-body">
			<h1 class="card-title">{{ t("กรุณาเปิดจากลิงก์ที่ได้รับ", "Please open the link you were sent") }}</h1>
			<p>
				{{
					t(
						"หน้านี้ใช้สำหรับแบบสำรวจ แบบประเมินโครงงาน และแบบฟอร์มอาจารย์ ซึ่งเปิดได้จากลิงก์ส่วนตัวในอีเมลเท่านั้น",
						"This site serves surveys, capstone evaluations and faculty forms. Each opens only from the personal link in your email.",
					)
				}}
			</p>
		</div>
	</div>
</template>
