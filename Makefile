.PHONY: setup test run export demo frontend dev

setup:
	cd backend && pip install -r requirements.txt
	cd frontend && npm ci

test:
	cd backend && python -m pytest -q

run:
	cd backend && python -m ra_lab.cli run-all

export:
	cd backend && python -m ra_lab.cli export

demo:
	cd backend && python -m ra_lab.cli demo

frontend:
	cd frontend && npm run build

dev:
	cd frontend && npm run dev
