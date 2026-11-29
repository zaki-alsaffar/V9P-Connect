# V9P-Connect

-------------------------------------------------------------
# docker-compose.yml
services:
  v9p-connect:
    image: ghcr.io/zaki-alsaffar/v9p-connect:latest
    container_name: v9p-connect
    restart: unless-stopped
    ports:
      - "8090:8080"
    volumes:
      - ./data:/data
    environment:
      - COOKIE_SECURE=0
    labels:
      - com.centurylinklabs.watchtower.enable=true

  watchtower:
    image: containrrr/watchtower
    container_name: v9p-watchtower
    restart: unless-stopped
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - /home/#divice name/.docker/config.json:/config.json:ro
    command: --interval 300 --label-enable --cleanup
---------------------------------------------------------------
# settings.json
{
  "username": "put-a-username",
  "password": "put-a-password"
}
