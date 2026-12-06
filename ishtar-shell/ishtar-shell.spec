# Shell defaults of the ishtar image (docs/ROOTFS-PLAN.md "Shell"): zsh with oh-my-zsh (pinned commit, system-wide in
# /usr/share/oh-my-zsh, no self-update), Fedora's autosuggestions and syntax highlighting, the Starship prompt
# (powerline bands) and Konsole with JetBrains Mono Nerd Font. New accounts get them from /etc/skel; the image copies
# /usr/share/ishtar-shell/zshrc over zsh's /etc/skel/.zshrc (a file of the zsh package). bash gets the same prompt
# (root) through /etc/profile.d.
%global omz_commit  2dee1cb94f5221de0bc13f4f3fa3680d58207f9e
%global omz_date    20261204
%global omz_sha256  604404f7e2f9255350bc19da4e850b268a0581110ba34f8863ec1923d24ea051

Name:           ishtar-shell
Version:        1.1
Release:        1%{?dist}
Summary:        zsh, oh-my-zsh and Starship defaults of the ishtar image
# oh-my-zsh: MIT; our files: GPL-2.0-only (as the rest of ishtar-packages)
License:        MIT AND GPL-2.0-only
URL:            https://github.com/lesser-panda/ishtar-packages
Source0:        https://github.com/ohmyzsh/ohmyzsh/archive/%{omz_commit}/ohmyzsh-%{omz_commit}.tar.gz
BuildArch:      noarch
Requires:       zsh
Requires:       zsh-autosuggestions
Requires:       zsh-syntax-highlighting
Requires:       git-core
Requires:       starship
Requires:       jetbrains-mono-nerd-fonts
Provides:       bundled(oh-my-zsh) = 0^%{omz_date}git%(c=%{omz_commit}; echo ${c:0:7})

%description
oh-my-zsh (pinned, system-wide), the Starship prompt configuration and the
Konsole profile used by the ishtar image. New users start from
/usr/share/ishtar-shell/zshrc; ~/.config/starship.toml replaces the default
prompt configuration.

%prep
echo "%{omz_sha256}  %{SOURCE0}" | sha256sum -c
%setup -q -n ohmyzsh-%{omz_commit}

%install
S=%{_sourcedir}/ishtar-shell-files
mkdir -p %{buildroot}%{_datadir}/oh-my-zsh
cp -a . %{buildroot}%{_datadir}/oh-my-zsh/
rm -rf %{buildroot}%{_datadir}/oh-my-zsh/.git* %{buildroot}%{_datadir}/oh-my-zsh/.github
# the upgrade/install tools write to $ZSH, which is read-only here: updates come with this package
rm -f %{buildroot}%{_datadir}/oh-my-zsh/tools/upgrade.sh %{buildroot}%{_datadir}/oh-my-zsh/tools/install.sh
install -Dm644 -t %{buildroot}%{_datadir}/ishtar-shell $S/zshrc $S/starship.toml $S/starship-init
install -Dm644 $S/ishtar-starship.sh %{buildroot}%{_sysconfdir}/profile.d/ishtar-starship.sh
install -Dm644 $S/Ishtar.profile %{buildroot}%{_datadir}/konsole/Ishtar.profile
install -Dm644 $S/konsolerc %{buildroot}%{_sysconfdir}/skel/.config/konsolerc

%files
%license LICENSE.txt
%{_datadir}/oh-my-zsh/
%{_datadir}/ishtar-shell/
%{_datadir}/konsole/Ishtar.profile
%config(noreplace) %{_sysconfdir}/profile.d/ishtar-starship.sh
%config(noreplace) %{_sysconfdir}/skel/.config/konsolerc

%changelog
* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.1-1
- Prompt: exit-status symbol from the Nerd Font (U+F00D); U+2718 is not in it and showed as a box.

* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.0-1
- oh-my-zsh 2dee1cb (2026-12-04), Starship powerline prompt, Konsole profile with JetBrains Mono Nerd Font.
