# V9P-Connect

A remote switch to wake, reboot and shut down
built to support Windows, Linux and MacOS


![macamg](screenshots/main.png)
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
## SSH

```bash
cd ~/v9p-connect

sudo ssh-keygen -t ed25519 -f data/keys/id_ed25519 -N ""

sudo cat data/keys/id_ed25519.pub
```
It prints one long line starting with ssh-ed25519, needed for later

## Windows settings
Windows needs a few settings before it will wake from a magic packet. There are three places to check, and the BIOS one is the most common culprit. Make sure the device is connected via Ethernet

- First, in the BIOS, look for something like Wake on LAN, Power On by PCI-E, or Resume by LAN, and enable it. Also turn off any ErP or EuP power saving option, because it cuts power to the network card.

- Second, in Windows, open Device Manager, find your Ethernet adapter under Network adapters, and open its properties. On the Power Management tab, tick Allow this device to wake the computer, and Only allow a magic packet to wake the computer. On the Advanced tab, enable Wake on Magic Packet.

- Third, turn off Fast Startup in Power Options, under Choose what the power buttons do, since it can stop wake from a full shutdown.

## Linux settings
## MacOS settings
on the Mac before the key step. First, check that Remote Login is switched on, in System Settings, then General, then Sharing, with your user allowed. Second, find the Mac's IP and MAC address: in System Settings, open Network, click Ethernet, then Details. The IP is on the first screen, and the MAC address is under Hardware.

Then add the Mac in the dashboard with the Add device menu: type Mac, those two addresses (IP and MAC address), and `username` as the SSH username. Don't press anything on it yet.

![macamg](screenshots/macamg.png)

Open Terminal on the Mac and type
```bash
whoami
```
Adding ssh key we created earlier after creating the necessary folders
```bash
mkdir -p ~/.ssh

nano ~/.ssh/authorized_keys
```
Paste the line (ssh Key), ex. `ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIFkmtsTz3zQlmGR/ulf5xsDcSFxYGM4napgkCKO+yTqL root@pi`
Then press Control and O, press enter to save, and press Control and X to exit.
Then run these two to lock the permissions down
```bash
chmod 600 ~/.ssh/authorized_keys

chmod 700 ~/.ssh
```
Mac: allow shutdown without a password
```bash
sudo mkdir -p /etc/sudoers.d
sudo visudo -f /etc/sudoers.d/v9p
```
Now press the letter `i` on your keyboard. The bottom should change to say INSERT.
Then paste this one line: `username ALL=(root) NOPASSWD: /sbin/shutdown` (Replace `username` with your mac username, Open a new Terminal and type `whoami`)
After pasting, press Escape, then type `:wq` and press Enter.

...
