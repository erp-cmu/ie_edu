"""Nightly compression of capstone PDFs with Ghostscript, ported from pdf_compress.sh.

The result replaces the original only when Ghostscript exits cleanly within the time limit, the output
is smaller and opens as a PDF. Each Capstone Submission records the outcome, so a file is tried once."""

import hashlib
import os
import subprocess

import frappe
from frappe.utils import cint

TIME_LIMIT = 300  # seconds per file
GS = [
	"gs",
	"-sDEVICE=pdfwrite",
	"-dCompatibilityLevel=1.4",
	"-dPDFSETTINGS=/ebook",
	"-dNOPAUSE",
	"-dQUIET",
	"-dBATCH",
]


def run(limit: int = 200) -> None:
	for name in frappe.get_all(
		"Capstone Submission", {"compress_status": "Pending"}, pluck="name", limit=limit, order_by="creation"
	):
		try:
			compress_submission(name)
		except Exception:
			frappe.log_error(title=f"Capstone PDF compression: {name}")
			frappe.db.set_value(
				"Capstone Submission", name, "compress_status", "Failed", update_modified=False
			)
		frappe.db.commit()


def _looks_like_pdf(path: str) -> bool:
	with open(path, "rb") as fh:
		if not fh.read(5).startswith(b"%PDF-"):
			return False
	try:
		from pypdf import PdfReader

		return len(PdfReader(path).pages) > 0
	except ImportError:
		return True
	except Exception:
		return False


def compress_submission(name: str) -> str:
	sub = frappe.get_doc("Capstone Submission", name)
	f = frappe.get_doc("File", {"file_url": sub.file})
	path = f.get_full_path()
	tmp = path + ".tmp"
	original = os.path.getsize(path)

	def finish(status, note=None, size=None):
		frappe.db.set_value(
			"Capstone Submission",
			name,
			{
				"compress_status": status,
				"compress_note": note,
				"original_size": original,
				"compressed_size": size,
			},
			update_modified=False,
		)
		return status

	try:
		proc = subprocess.run(
			[*GS, f"-sOutputFile={tmp}", path], capture_output=True, timeout=TIME_LIMIT, check=False
		)
	except subprocess.TimeoutExpired:
		_remove(tmp)
		return finish("Failed", f"Ghostscript took longer than {TIME_LIMIT} s")
	if proc.returncode != 0 or not os.path.exists(tmp):
		_remove(tmp)
		return finish("Failed", (proc.stderr or b"").decode(errors="replace")[-500:] or "Ghostscript failed")
	new = os.path.getsize(tmp)
	if new >= original:
		_remove(tmp)
		return finish("Not Smaller", None, new)
	if not _looks_like_pdf(tmp):
		_remove(tmp)
		return finish("Failed", "The compressed file does not open as a PDF")
	os.replace(tmp, path)
	with open(path, "rb") as fh:
		content_hash = hashlib.md5(fh.read(), usedforsecurity=False).hexdigest()
	frappe.db.set_value(
		"File", f.name, {"file_size": cint(new), "content_hash": content_hash}, update_modified=False
	)
	return finish("Compressed", None, new)


def _remove(path: str) -> None:
	if os.path.exists(path):
		os.remove(path)
