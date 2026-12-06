# JetBrains Mono with the Nerd Fonts glyphs (powerline separators, git and language icons) that the Starship prompt of
# ishtar-shell uses; the terminal font of the image. Upstream release archive, pinned by version and sha256
# (SHA-256.txt of the release). Only the "Mono" family: strictly single-width glyphs, right for terminals.
%global sha256 04d5e8f903693f9dd13e16f867e994834e681eb3c72c0d337a770dcda09010cf

Name:           jetbrains-mono-nerd-fonts
Version:        3.5.1
Release:        1%{?dist}
Summary:        JetBrains Mono patched with Nerd Fonts glyphs, for terminals
License:        OFL-1.1
URL:            https://github.com/ryanoasis/nerd-fonts
Source0:        %{url}/releases/download/v%{version}/JetBrainsMono.tar.xz
BuildArch:      noarch
Requires:       fontconfig

%description
The JetBrains Mono typeface with the Nerd Fonts icon glyphs added
("JetBrainsMono Nerd Font Mono"), for terminal prompts such as Starship.

%prep
echo "%{sha256}  %{SOURCE0}" | sha256sum -c
%setup -q -c

%install
install -Dm644 -t %{buildroot}%{_datadir}/fonts/jetbrains-mono-nerd JetBrainsMonoNerdFontMono-*.ttf

%files
%license OFL.txt
%doc README.md
%{_datadir}/fonts/jetbrains-mono-nerd/

%changelog
* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 3.5.1-1
- Nerd Fonts 3.5.1, JetBrainsMono Nerd Font Mono.
