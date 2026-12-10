# ── Variables ───────────────────────────────────────
PYTHON   := .venv/bin/python
UVICORN  := .venv/bin/uvicorn
APP      := api.fast:app
HOST     := 0.0.0.0
PORT     := 8000

# ── Public targets ─────────────────────────────────
run-api:  ## Start the FastAPI server (reload on code changes)
	uv run uvicorn api.fast:app

# Build the docker in local machine
docker_build_local:
	docker build -t ${IMAGE_NAME}:dev .
# run the docker in local machine
docker_run:
	docker run -p 8000:8080 ${IMAGE_NAME}:dev

build_test_local:
	${MAKE} docker_build_local
	${MAKE} docker_run

docker_build_cloud:
	docker build --platform linux/amd64 -t ${GAR_IMAGE_NAME}:prod .

docker_push:
	docker push ${GAR_IMAGE_NAME}:prod

docker_deploy:
	gcloud run deploy --image ${GAR_IMAGE_NAME}:prod --allow-unauthenticated --region ${GCP_REGION} --env-vars-file production.env

build_deploy_cloud:
	${MAKE} docker_build_cloud
	${MAKE} docker_push
	${MAKE} docker_deploy
