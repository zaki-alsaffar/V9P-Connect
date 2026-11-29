# V9P-Connect

A remote switch to wake, reboot and shut down
built to support Windows, Linux and MacOO

## docker-compose.yml
- Replace `#divice name` to you server/divice user `- /home/#divice name/.docker/config.json:/config.json:ro`
- It runs the site on port 8090, keeps your settings in the data folder, and runs Watchtower, which checks GitHub every 5 minutes and updates the site when a new image is published. Watchtower only touches containers with the label shown below, so your other containers are left alone.
```bash
# creating compose
nano docker-compose.yml
```
```bash
# Copy the code and paste it in. Then press Control and O, press enter to save, and press Control and X to exit.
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
    image: nickfedor/watchtower
    container_name: v9p-watchtower
    restart: unless-stopped
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
      - /home/#divice name/.docker/config.json:/config.json:ro
    command: --interval 300 --label-enable --cleanup
```

## settings.json
This holds your login. Change the two values to your own username and password before saving. When the app starts, it replaces the plain password with a secure hash, so the readable password disappears from the file after the first start.
```bash
# creating user
nano data/settings.json
```
```bash
# Copy the code and paste it in. Then press Control and O, press enter to save, and press Control and X to exit.
{
  "username": "put-a-username",
  "password": "put-a-password"
}
```
## Windows settings 
