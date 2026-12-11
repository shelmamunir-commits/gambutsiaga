REGISTRY ?= ghcr.io/shelmamunir-commits
TAG ?= latest

.PHONY: up down build push deploy test sizes

up:
	docker compose -f docker/docker-compose.yml up -d --build

down:
	docker compose -f docker/docker-compose.yml down

build:
	docker build -f docker/frontend.Dockerfile -t $(REGISTRY)/gambutsiaga-frontend:$(TAG) .
	docker build -f docker/backend-api.Dockerfile -t $(REGISTRY)/gambutsiaga-backend-api:$(TAG) .
	docker build -f docker/model-service.Dockerfile -t $(REGISTRY)/gambutsiaga-model-service:$(TAG) .

push:
	docker push $(REGISTRY)/gambutsiaga-frontend:$(TAG)
	docker push $(REGISTRY)/gambutsiaga-backend-api:$(TAG)
	docker push $(REGISTRY)/gambutsiaga-model-service:$(TAG)

sizes:
	docker images --filter=reference='$(REGISTRY)/gambutsiaga-*'

deploy:
	kubectl apply -f k8s/

test:
	curl -sf http://localhost:8001/healthz && curl -sf http://localhost:8000/healthz