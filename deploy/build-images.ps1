param(
    [string]$Version = "latest",
    [string]$Registry = ""
)

$ErrorActionPreference = "Stop"

function ImageName([string]$name) {
    if ($Registry) {
        return "$Registry/$name`:$Version"
    }
    return "$name`:$Version"
}

docker build -f docker/Dockerfile.gateway -t (ImageName "minitrack-gateway") .
docker build -f docker/Dockerfile --build-arg SERVICE_DIR=user_service -t (ImageName "minitrack-user-service") .
docker build -f docker/Dockerfile --build-arg SERVICE_DIR=main_service -t (ImageName "minitrack-main-service") .
docker build -f docker/Dockerfile --build-arg SERVICE_DIR=notification_service -t (ImageName "minitrack-notification-service") .

