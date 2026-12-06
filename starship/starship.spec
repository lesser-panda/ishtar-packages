# Starship is not in Fedora: this repackages the upstream release binary (static, musl) for aarch64, pinned by version
# and sha256 (the .sha256 file published with the release). Shell completions are generated from the binary.
%global debug_package %{nil}
%global _missing_build_ids_terminate_build 0
%global sha256 341f5cbf24699fa0b27ec88965ad25f862ea09e15d35a543fd6ffdff1d2aa00d

Name:           starship
Version:        1.27.0
Release:        1%{?dist}
Summary:        Minimal, fast and customizable prompt for any shell
License:        ISC
URL:            https://github.com/starship/starship
Source0:        %{url}/releases/download/v%{version}/starship-aarch64-unknown-linux-musl.tar.gz
Source1:        https://raw.githubusercontent.com/starship/starship/v%{version}/LICENSE
ExclusiveArch:  aarch64

%description
Starship shows the current directory, git branch and status, language
environments, the last command's duration and exit status in the shell prompt.
Upstream's release binary, pinned by version and checksum.

%prep
echo "%{sha256}  %{SOURCE0}" | sha256sum -c
%setup -q -c
cp %{SOURCE1} LICENSE

%build
./starship completions bash > starship.bash
./starship completions zsh > _starship

%install
install -Dm755 starship %{buildroot}%{_bindir}/starship
install -Dm644 starship.bash %{buildroot}%{_datadir}/bash-completion/completions/starship
install -Dm644 _starship %{buildroot}%{_datadir}/zsh/site-functions/_starship

%files
%license LICENSE
%{_bindir}/starship
%{_datadir}/bash-completion/completions/starship
%{_datadir}/zsh/site-functions/_starship

%changelog
* Sun Dec 06 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 1.27.0-1
- Upstream release binary 1.27.0 (1.28.0 was hours old when this was packaged).
