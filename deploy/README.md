# Docker Swarm deployment

Stack-режим нужен для горизонтального масштабирования и горячих обновлений. В Swarm состояние задается декларативно: меняете `docker-stack.yml`, версию образа или число реплик и снова выполняете deploy. Swarm применяет только отличие конфигурации.

Сервисы получают SIGTERM при обновлении/остановке. В образах задан `STOPSIGNAL SIGTERM`, в stack задан `stop_grace_period: 30s`.

## Локальный single-node Swarm

```powershell
docker swarm init
.\deploy\build-images.ps1 -Version latest
docker stack deploy --resolve-image never -c docker-stack.yml minitrack
```

## Обновление версии

```powershell
.\deploy\build-images.ps1 -Version v2
$env:MINITRACK_VERSION="v2"
docker stack deploy --resolve-image never -c docker-stack.yml minitrack
```

## Изменение числа реплик

```powershell
$env:MAIN_SERVICE_REPLICAS="5"
docker stack deploy --resolve-image never -c docker-stack.yml minitrack
```

Swarm увидит изменение `deploy.replicas` и приведет сервис к новому состоянию без ручного пересоздания остальных контейнеров.

## Проверка

```powershell
docker stack services minitrack
docker stack ps minitrack
docker service logs minitrack_main-service
```

## Остановка

```powershell
docker stack rm minitrack
```
