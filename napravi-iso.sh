#!/bin/bash
# Pravi ArkadaOS ISO. Pokrenuti na Debian 13: sudo ./napravi-iso.sh
set -euo pipefail
[ "$EUID" -eq 0 ] || { echo "Pokreni sa sudo"; exit 1; }
SRC="$(cd "$(dirname "$0")" && pwd)"
apt-get update && apt-get install -y live-build
mkdir -p /var/tmp/arkada-build && cd /var/tmp/arkada-build
lb clean --purge 2>/dev/null || true
lb config --distribution trixie --architectures amd64 \
  --archive-areas "main contrib non-free non-free-firmware" \
  --binary-images iso-hybrid --chroot-squashfs-compression-type zstd \
  --bootappend-live "boot=live components username=igrac locales=sr_RS.UTF-8 keyboard-layouts=rs keyboard-variants=latin"

mkdir -p config/package-lists config/hooks/normal \
  config/includes.chroot/opt/arkada config/includes.chroot/etc/skel/.config/autostart \
  config/includes.chroot/etc/skel/Desktop config/includes.chroot/etc/skel/Emulatori/switch \
  config/includes.chroot/etc/skel/Igre/switch

cat > config/package-lists/arkada.list.chroot <<'L'
task-kde-desktop
plasma-nm
sddm
flatpak
curl
gnupg
ca-certificates
jq
unzip
python3-pyqt6
python3-pygame
fonts-inter
papirus-icon-theme
libfuse2t64
mesa-vulkan-drivers
vulkan-tools
firmware-linux
firmware-amd-graphics
firmware-iwlwifi
firmware-realtek
calamares
calamares-settings-debian
L

install -m755 "$SRC/arkada.py" config/includes.chroot/opt/arkada/arkada.py
cat > config/includes.chroot/etc/skel/.config/autostart/arkada.desktop <<'D'
[Desktop Entry]
Type=Application
Name=ArkadaOS
Exec=/opt/arkada/arkada.py
Icon=applications-games
D
cp config/includes.chroot/etc/skel/.config/autostart/arkada.desktop config/includes.chroot/etc/skel/Desktop/
chmod +x config/includes.chroot/etc/skel/Desktop/arkada.desktop

# Elegantan tamni izgled
cat > config/includes.chroot/etc/skel/.config/kdeglobals <<'K'
[KDE]
LookAndFeelPackage=org.kde.breezedark.desktop
[General]
ColorScheme=BreezeDark
[Icons]
Theme=Papirus-Dark
K

cat > config/hooks/normal/0500-arkada.hook.chroot <<'H'
#!/bin/bash
set -e
# Brave (zvanicni repozitorijum)
curl -fsSLo /usr/share/keyrings/brave-browser-archive-keyring.gpg https://brave-browser-apt-release.s3.brave.com/brave-browser-archive-keyring.gpg
curl -fsSLo /etc/apt/sources.list.d/brave-browser-release.sources https://brave-browser-apt-release.s3.brave.com/brave-browser.sources
apt-get update && apt-get install -y brave-browser

# Claude Desktop (zvanicni Anthropic repozitorijum, beta za Linux)
KEY=/usr/share/keyrings/claude-desktop-archive-keyring.asc
curl -fsSLo $KEY https://downloads.claude.ai/claude-desktop/key.asc
gpg --show-keys --with-colons $KEY | grep -q 31DDDE24DDFAB679F42D7BD2BAA929FF1A7ECACE
echo "deb [arch=amd64 signed-by=$KEY] https://downloads.claude.ai/claude-desktop/apt/stable stable main" > /etc/apt/sources.list.d/claude-desktop.list
apt-get update && apt-get install -y claude-desktop

# Bez Firefox-a; Brave je podrazumevani
apt-get purge -y 'firefox-esr*'
mkdir -p /etc/skel/.config /etc/skel/Desktop
printf '[Default Applications]\ntext/html=brave-browser.desktop\nx-scheme-handler/http=brave-browser.desktop\nx-scheme-handler/https=brave-browser.desktop\n' > /etc/skel/.config/mimeapps.list
for d in brave-browser claude-desktop com.anthropic.Claude; do
  [ -f /usr/share/applications/$d.desktop ] && install -m755 /usr/share/applications/$d.desktop /etc/skel/Desktop/
done

# Emulatori sa Flathub-a
flatpak remote-add --system --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo
for app in net.pcsx2.PCSX2 net.rpcs3.RPCS3 org.ppsspp.PPSSPP org.DolphinEmu.dolphin-emu info.cemu.Cemu app.xemu.xemu org.libretro.RetroArch; do
  flatpak install --system -y --noninteractive flathub "$app" || echo "$app" >> /opt/arkada/NIJE-INSTALIRANO.txt
done

# RetroArch jezgra
mkdir -p /opt/arkada/cores
for c in fceumm snes9x mgba gambatte genesis_plus_gx mupen64plus_next; do
  curl -fsSL "https://buildbot.libretro.com/nightly/linux/x86_64/latest/${c}_libretro.so.zip" -o /tmp/core.zip &&
    unzip -o /tmp/core.zip -d /opt/arkada/cores || echo "jezgro $c" >> /opt/arkada/NIJE-INSTALIRANO.txt
done
rm -f /tmp/core.zip

# DuckStation i Xenia Canary sa zvanicnih GitHub izdanja
asset() { curl -fsSL "https://api.github.com/repos/$1/releases/$2" | jq -r '.assets[].browser_download_url' | grep -iE "$3" | head -n1; }
url=$(asset stenzek/duckstation tags/latest '/duckstation-x64\.AppImage$') &&
  curl -fL "$url" -o /opt/arkada/duckstation.AppImage && chmod 755 /opt/arkada/duckstation.AppImage ||
  echo DuckStation >> /opt/arkada/NIJE-INSTALIRANO.txt

url=$(asset xenia-canary/xenia-canary-releases latest 'linux.*(AppImage|tar\.gz|tar\.xz)$') || url=""
mkdir -p /opt/arkada/xenia-files
case "$url" in
  *.AppImage) curl -fL "$url" -o /opt/arkada/xenia-files/xenia.AppImage; bin=/opt/arkada/xenia-files/xenia.AppImage ;;
  *.tar.*) curl -fL "$url" | tar -x $([[ $url == *.gz ]] && echo -z || echo -J) -C /opt/arkada/xenia-files
           bin=$(find /opt/arkada/xenia-files -type f -name 'xenia_canary*' | head -n1) ;;
  *) bin="" ;;
esac
if [ -n "$bin" ]; then chmod 755 "$bin"; ln -sf "$bin" /opt/arkada/xenia
else echo Xenia >> /opt/arkada/NIJE-INSTALIRANO.txt
  echo "Xenia fajlovi u poslednjem izdanju:"
  curl -sSL https://api.github.com/repos/xenia-canary/xenia-canary-releases/releases/latest | jq -r '.assets[]?.name, .message?' || true
fi
H
chmod +x config/hooks/normal/0500-arkada.hook.chroot

lb build
cp ./*.iso "$SRC/ArkadaOS.iso"
echo "GOTOVO: $SRC/ArkadaOS.iso"
[ -f chroot/opt/arkada/NIJE-INSTALIRANO.txt ] && { echo "Nije instalirano:"; cat chroot/opt/arkada/NIJE-INSTALIRANO.txt; }
exit 0
