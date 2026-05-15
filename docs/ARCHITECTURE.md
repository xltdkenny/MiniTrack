# MiniTrack architecture notes

## Microservice boundaries

MiniTrack is split into independently deployable services:

- `user-service` owns users, roles, guest links, JWT creation and RBAC permission embedding.
- `main-service` owns departments, boards, columns, tasks, comments and attachments.
- `notification-service` owns notifications.

Each service has its own PostgreSQL database. Services do not share tables and do not reach into each other's database.

## Broker

RabbitMQ is the asynchronous integration layer. `main-service` publishes notification events to durable queue `notification.events`. `notification-service` consumes the queue and stores notifications in `notification-db`.

This removes a direct runtime dependency from task/comment workflows to `notification-service`. Multiple notification-service replicas can consume the same queue safely: RabbitMQ distributes messages between replicas.

## Horizontal scaling

The business services are stateless. State is outside service containers:

- persistent state: PostgreSQL volumes
- integration state: RabbitMQ queue
- user auth state: JWT
- frontend state: browser storage

Docker Swarm uses service DNS/VIP load balancing. Containers are addressed by service name, not by fixed container names or host ports.

Default stack replicas:

- `gateway`: 2
- `user-service`: 2
- `main-service`: 3
- `notification-service`: 2
- databases and RabbitMQ: 1 each

## Hot updates

`docker-stack.yml` defines `deploy.update_config` and `rollback_config` for replicated services:

- one replica is updated at a time
- `start-first` is used for business services and gateway
- failed updates roll back automatically

Changing an image tag or replica count and running `docker stack deploy` again is enough. Swarm compares the desired configuration with the current state and applies only the difference.

## SIGTERM and graceful shutdown

Docker images declare `STOPSIGNAL SIGTERM`, and compose/stack files set `stop_grace_period: 30s`.

Uvicorn receives SIGTERM and runs FastAPI lifespan shutdown. `notification-service` stops its RabbitMQ consumer in lifespan shutdown, closes the broker connection and waits for the consumer thread to finish.

