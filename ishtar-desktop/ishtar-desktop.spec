# Defaults of the ishtar image that are not hardware integration (that is ishtar-config): choices about how the
# system is set up, kept in a package so installed systems get updates (files baked into the image never change).
# - shell: zsh with oh-my-zsh (pinned commit, system-wide in /usr/share/oh-my-zsh, no self-update), Fedora's
#   autosuggestions and syntax highlighting, the Starship prompt (powerline bands), Konsole with JetBrains Mono Nerd
#   Font, the same prompt for bash (root) through /etc/profile.d. New accounts get /usr/share/ishtar-desktop/zshrc:
#   the image copies it over zsh's /etc/skel/.zshrc (a file of the zsh package).
# - Chinese: touch keyboard English + Pinyin, fcitx5 Pinyin defaults, ishtar-misans (downloads MiSans, which may not
#   be redistributed) and its fontconfig rule.
# - first-boot wizard (plasma-setup) laid out for a phone screen.
# - a 4 GiB swap file on the btrfs root (overflow behind zram).
# - administrators (wheel) get the docker group (plasma-setup creates accounts through AccountsService, which ignores
#   useradd's GROUPS default).
# - ishtar-osk-rescue (user service): restarts plasma-keyboard after it lost its screen (monitor unplugged in
#   "external only" mode; KDE bug 483352); ishtar-osk-rescue-greeter does the same for the login screen, whose
#   layout can be synced from the user's. Both go when that bug is fixed.
# - Docker next to Podman: /etc/docker/daemon.json ip-forward-no-drop (Docker 28+), so starting Docker does not set the
#   system-wide FORWARD policy to DROP, which cut every Podman container off the network (E077).
# - FEX: /usr/share/fex-emu/Config.json RootFS = default.ero (fex-emu-rootfs-fedora's image; nothing else sets it:
#   Fedora's own users pass it through muvm) (E077).
%global omz_commit  2dee1cb94f5221de0bc13f4f3fa3680d58207f9e
%global omz_date    20261204
%global omz_sha256  604404f7e2f9255350bc19da4e850b268a0581110ba34f8863ec1923d24ea051

Name:           ishtar-desktop
Version:        1.7
Release:        1%{?dist}
Summary:        Desktop and system defaults of the ishtar Fedora image
# oh-my-zsh: MIT; our files: GPL-2.0-only (as the rest of ishtar-packages)
License:        MIT AND GPL-2.0-only
URL:            https://github.com/lesser-panda/ishtar-packages
Source0:        https://github.com/ohmyzsh/ohmyzsh/archive/%{omz_commit}/ohmyzsh-%{omz_commit}.tar.gz
BuildArch:      noarch
BuildRequires:  systemd-rpm-macros
# shell
Requires:       zsh
Requires:       zsh-autosuggestions
Requires:       zsh-syntax-highlighting
Requires:       git-core
Requires:       starship
Requires:       jetbrains-mono-nerd-fonts
# ishtar-misans
Requires:       fontconfig
Requires:       python3
Requires:       curl
# swap file, docker group
Requires:       btrfs-progs
Requires:       shadow-utils
# on-screen keyboard rescue
Requires:       procps-ng
# external drives in Dolphin (Solid's UDisks backend; Fedora KDE gets it from the comps group, not as a
# recommendation, so a build without weak dependencies missed it)
Requires:       udisks2
Provides:       bundled(oh-my-zsh) = 0^%{omz_date}git%(c=%{omz_commit}; echo ${c:0:7})
# 1.1 was called ishtar-shell; the Chinese, swap and plasma-setup files came from ishtar-config < 0.5.0
Obsoletes:      ishtar-shell < 1.2
Provides:       ishtar-shell = %{version}-%{release}
Conflicts:      ishtar-config < 0.5.0

%description
Defaults of the ishtar Fedora image that are choices rather than hardware
support: zsh with oh-my-zsh and the Starship prompt, Konsole with a Nerd Font,
Chinese input (touch keyboard Pinyin, fcitx5) and the MiSans downloader, the
first-boot wizard laid out for a phone, a swap file, the docker group for
administrators, and a rescue for the on-screen keyboard after a monitor unplug.

%prep
echo "%{omz_sha256}  %{SOURCE0}" | sha256sum -c
%setup -q -n ohmyzsh-%{omz_commit}

%install
S=%{_sourcedir}/ishtar-desktop-files
# shell
mkdir -p %{buildroot}%{_datadir}/oh-my-zsh
cp -a . %{buildroot}%{_datadir}/oh-my-zsh/
rm -rf %{buildroot}%{_datadir}/oh-my-zsh/.git* %{buildroot}%{_datadir}/oh-my-zsh/.github
# the upgrade/install tools write to $ZSH, which is read-only here: updates come with this package
rm -f %{buildroot}%{_datadir}/oh-my-zsh/tools/upgrade.sh %{buildroot}%{_datadir}/oh-my-zsh/tools/install.sh
install -Dm644 -t %{buildroot}%{_datadir}/ishtar-desktop $S/shell/zshrc $S/shell/starship.toml $S/shell/starship-init
install -Dm644 $S/shell/ishtar-starship.sh %{buildroot}%{_sysconfdir}/profile.d/ishtar-starship.sh
install -Dm644 $S/shell/Ishtar.profile %{buildroot}%{_datadir}/konsole/Ishtar.profile
install -Dm644 $S/shell/konsolerc %{buildroot}%{_sysconfdir}/skel/.config/konsolerc
# Chinese
install -Dm755 $S/bin/ishtar-misans %{buildroot}%{_bindir}/ishtar-misans
install -Dm644 $S/fonts/64-ishtar-misans.conf %{buildroot}%{_datadir}/fontconfig/conf.avail/64-ishtar-misans.conf
mkdir -p %{buildroot}%{_sysconfdir}/fonts/conf.d
ln -s ../../..%{_datadir}/fontconfig/conf.avail/64-ishtar-misans.conf %{buildroot}%{_sysconfdir}/fonts/conf.d/64-ishtar-misans.conf
install -Dm644 $S/xdg/plasmakeyboardrc %{buildroot}%{_sysconfdir}/xdg/plasmakeyboardrc
install -Dm644 -t %{buildroot}%{_sysconfdir}/xdg/fcitx5 $S/xdg/fcitx5/profile
install -Dm644 -t %{buildroot}%{_sysconfdir}/xdg/fcitx5/conf $S/xdg/fcitx5/conf/*.conf
# first-boot wizard
install -Dm644 $S/tmpfiles/ishtar-plasma-setup.conf %{buildroot}%{_tmpfilesdir}/ishtar-plasma-setup.conf
# swap file, docker group
install -Dm755 $S/libexec/ishtar-swapfile %{buildroot}%{_libexecdir}/ishtar-desktop/ishtar-swapfile
install -Dm644 -t %{buildroot}%{_unitdir} $S/systemd/*.service $S/systemd/*.swap $S/systemd/*.path
install -Dm644 $S/preset/80-ishtar-desktop.preset %{buildroot}%{_presetdir}/80-ishtar-desktop.preset
# on-screen keyboard rescue
install -Dm755 $S/libexec/ishtar-osk-rescue %{buildroot}%{_libexecdir}/ishtar-desktop/ishtar-osk-rescue
install -Dm644 $S/systemd/user/ishtar-osk-rescue.service %{buildroot}%{_userunitdir}/ishtar-osk-rescue.service
install -Dm644 $S/preset/80-ishtar-desktop-user.preset %{buildroot}%{_userpresetdir}/80-ishtar-desktop-user.preset
# containers, x86 programs
install -Dm644 $S/docker/daemon.json %{buildroot}%{_sysconfdir}/docker/daemon.json
install -Dm644 $S/fex/Config.json %{buildroot}%{_datadir}/fex-emu/Config.json

%post
%systemd_post ishtar-swapfile.service var-swap-swapfile.swap ishtar-docker-group.path ishtar-docker-group.service ishtar-osk-rescue-greeter.service
%systemd_user_post ishtar-osk-rescue.service

%preun
%systemd_preun ishtar-swapfile.service var-swap-swapfile.swap ishtar-docker-group.path ishtar-docker-group.service ishtar-osk-rescue-greeter.service
%systemd_user_preun ishtar-osk-rescue.service

# the preset macros act only on a first install: systems that had an older ishtar-desktop get the newer units here
# (rpm allows one trigger per package and condition: ishtar-osk-rescue is new in 1.3, the greeter's in 1.6)
%triggerpostun -- ishtar-desktop < 1.6-1
systemctl --no-reload --global preset ishtar-osk-rescue.service >/dev/null 2>&1 || :
systemctl --no-reload preset ishtar-osk-rescue-greeter.service >/dev/null 2>&1 || :
systemctl start --no-block ishtar-osk-rescue-greeter.service >/dev/null 2>&1 || :

%postun
%systemd_postun ishtar-docker-group.path ishtar-docker-group.service
%systemd_postun_with_restart ishtar-osk-rescue-greeter.service

%files
%license LICENSE.txt
%{_datadir}/oh-my-zsh/
%{_datadir}/ishtar-desktop/
%{_datadir}/konsole/Ishtar.profile
%config(noreplace) %{_sysconfdir}/profile.d/ishtar-starship.sh
%config(noreplace) %{_sysconfdir}/skel/.config/konsolerc
%{_bindir}/ishtar-misans
%{_datadir}/fontconfig/conf.avail/64-ishtar-misans.conf
%{_sysconfdir}/fonts/conf.d/64-ishtar-misans.conf
%config(noreplace) %{_sysconfdir}/xdg/plasmakeyboardrc
%dir %{_sysconfdir}/xdg/fcitx5
%dir %{_sysconfdir}/xdg/fcitx5/conf
%config(noreplace) %{_sysconfdir}/xdg/fcitx5/profile
%config(noreplace) %{_sysconfdir}/xdg/fcitx5/conf/pinyin.conf
%config(noreplace) %{_sysconfdir}/xdg/fcitx5/conf/cloudpinyin.conf
%{_tmpfilesdir}/ishtar-plasma-setup.conf
%{_libexecdir}/ishtar-desktop/
%{_unitdir}/ishtar-swapfile.service
%{_unitdir}/var-swap-swapfile.swap
%{_unitdir}/ishtar-docker-group.service
%{_unitdir}/ishtar-docker-group.path
%{_unitdir}/ishtar-osk-rescue-greeter.service
%{_presetdir}/80-ishtar-desktop.preset
%{_userunitdir}/ishtar-osk-rescue.service
%{_userpresetdir}/80-ishtar-desktop-user.preset
%config(noreplace) %{_sysconfdir}/docker/daemon.json
%{_datadir}/fex-emu/Config.json

%changelog
* Sun Dec 20 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.7-1
- Require udisks2: without it Dolphin does not list USB drives (the kernel and Info Center saw them, nothing could
  mount them from the desktop).

* Tue Dec 08 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.6-1
- ishtar-osk-rescue-greeter.service: the on-screen keyboard rescue for the login screen too (its display layout can
  now be synced from the user's, monitor only, so unplugging the monitor there hit KDE bug 483352 as well).

* Mon Dec 07 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.5-1
- /etc/docker/daemon.json: ip-forward-no-drop (Podman containers kept their network after Docker started).
- /usr/share/fex-emu/Config.json: RootFS default.ero, so FEX finds Fedora's x86 root filesystem.

* Mon Dec 07 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.4-1
- ishtar-swapfile.service waits for the /var/swap mount (top-level subvolume on new installs).

* Mon Dec 07 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.3-3
- The enable trigger also covers 1.3-1 and 1.3-2 (both shipped without it working on upgrades).

* Mon Dec 07 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.3-2
- Enable ishtar-osk-rescue on upgrades from < 1.3 too (the preset macro only runs on first installs).

* Mon Dec 07 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.3-1
- ishtar-osk-rescue user service: restarts plasma-keyboard when it lost its screen (monitor unplugged in "external
  only" mode left it ~3x too big; KDE bug 483352).

* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.2-1
- Renamed from ishtar-shell; takes over the image defaults that are not hardware integration from ishtar-config
  0.4.x (Chinese input defaults, ishtar-misans, plasma-setup phone layout, swap file) and the docker group units
  from the image recipe. Shell files now under /usr/share/ishtar-desktop.

* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.1-1
- Prompt: exit-status symbol from the Nerd Font (U+F00D); U+2718 is not in it and showed as a box.

* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.0-1
- oh-my-zsh 2dee1cb (2026-12-04), Starship powerline prompt, Konsole profile with JetBrains Mono Nerd Font.
