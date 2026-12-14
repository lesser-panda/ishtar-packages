# Linux for the Xiaomi 13 Ultra (ishtar): upstream release candidate + the ishtar-kernel patch series and config.
# CI passes the ishtar-kernel commit: --define "ik_commit <sha>" --define "ik_date YYYYMMDDHHMMSS" (commit time, UTC).
# The full timestamp keeps releases in order: with the date alone two builds of one day were ordered by their commit
# hash (rpmvercmp compares "git10ebf5a" and "git7b17660" as numbers 10 > 7), so an older kernel could win (E058).
%{!?ik_commit:%global ik_commit 0000000000000000000000000000000000000000}
%{!?ik_date:%global ik_date 19700101000000}
%global ik_short %(c=%{ik_commit}; echo ${c:0:7})
# upstream version: CI (ci/kernel-plan.sh) passes up_tag/up_version/up_pre for the testing candidate; the defaults are
# the series' own base. rc: X.Y.0-0.rcN.<date>git<hash>; final: X.Y.0-1.<date>git<hash> (sorts after every rc).
%{!?up_tag:%global up_tag v7.4-rc5}
%{!?up_version:%global up_version 7.4.0}
%{!?up_pre:%global up_pre 0.rc5}
%global upstream_tag %{up_tag}
%global upstream_dir linux-%(t=%{up_tag}; echo ${t#v})
%global krel %{version}-%{release}.%{_target_cpu}
%global debug_package %{nil}

Name:           kernel-ishtar
Version:        %{up_version}
# one version per (upstream tag, ishtar-kernel commit); CI skips a version that is already published and never replaces
# one. A change to this spec alone therefore needs a new ishtar-kernel commit (or a release suffix here) to reach phones.
Release:        %{up_pre}.%{ik_date}git%{ik_short}%{?dist}
Summary:        Linux kernel for the Xiaomi 13 Ultra (ishtar)
License:        GPL-2.0-only
URL:            https://github.com/lesser-panda/ishtar-kernel
# git.kernel.org's snapshot of the tag (same tree and top directory as GitHub's archive, which rate-limits new tags)
Source0:        https://git.kernel.org/torvalds/t/%{upstream_dir}.tar.gz
Source1:        %{url}/archive/%{ik_commit}/ishtar-kernel-%{ik_commit}.tar.gz

ExclusiveArch:  aarch64
BuildRequires:  gcc
BuildRequires:  make
BuildRequires:  bc
BuildRequires:  bison
BuildRequires:  flex
BuildRequires:  perl-interpreter
BuildRequires:  python3
BuildRequires:  openssl-devel
BuildRequires:  elfutils-libelf-devel
BuildRequires:  kmod
BuildRequires:  hostname
BuildRequires:  findutils
BuildRequires:  diffutils
BuildRequires:  patch
BuildRequires:  rsync
BuildRequires:  tar
BuildRequires:  xz
# Rust support (the Android binder for Waydroid is Rust-only since 7.x): rustc, the standard library source, bindgen
BuildRequires:  rust
BuildRequires:  rust-src
BuildRequires:  bindgen-cli

Provides:       installonlypkg(kernel)
Provides:       kernel-uname-r = %{krel}
Requires(posttrans): systemd-udev
Requires(posttrans): dracut
Requires(preun): systemd-udev

%description
Mainline Linux %{upstream_tag} with the patches that run the Xiaomi 13 Ultra
(ishtar, Snapdragon 8 Gen 2 / SM8550): display panel, touchscreen, Wi-Fi,
Bluetooth, audio, battery and charger firmware interface, sensors via the ADSP.
Patch series and config: %{url} (commit %{ik_short}).

The kernel, its modules and the device tree are installed under
/usr/lib/modules/%{krel}; kernel-install then builds the initramfs and hands
the kernel to the installed boot loader integration.

%prep
%setup -q -n %{upstream_dir} -a 1
IK=ishtar-kernel-%{ik_commit}
while read -r p; do
  [ -n "$p" ] || continue
  patch -p1 -s --no-backup-if-mismatch < $IK/patches/$p
done < $IK/patches/series
cp $IK/config/ishtar.config .config
# the kernel release is the package release, so every build installs side by side
sed -i "s/^EXTRAVERSION.*/EXTRAVERSION = -%{release}.%{_target_cpu}/" Makefile
scripts/config --set-str LOCALVERSION "" --disable LOCALVERSION_AUTO --disable WERROR \
               --set-str INITRAMFS_SOURCE ""
make ARCH=arm64 olddefconfig
# Kconfig drops options silently when a dependency is missing (no Rust toolchain = no binder): fail instead
for o in RUST ANDROID_BINDER_IPC_RUST BTRFS_FS SECURITY_SELINUX BRIDGE_NETFILTER; do
  grep -q "^CONFIG_$o=y" .config || { echo "CONFIG_$o missing after olddefconfig" >&2; exit 1; }
done
[ "$(make -s ARCH=arm64 kernelrelease)" = "%{krel}" ]

%build
make ARCH=arm64 %{?_smp_mflags} Image modules dtbs

%install
M=%{buildroot}/usr/lib/modules/%{krel}
make ARCH=arm64 INSTALL_MOD_PATH=%{buildroot}/usr INSTALL_MOD_STRIP=1 DEPMOD=/bin/true modules_install
rm -f $M/build $M/source
install -Dm644 arch/arm64/boot/Image $M/vmlinuz
install -Dm644 arch/arm64/boot/dts/qcom/sm8550-xiaomi-ishtar.dtb $M/dtb/qcom/sm8550-xiaomi-ishtar.dtb
install -Dm644 System.map $M/System.map
install -Dm644 .config $M/config
install -Dm644 Module.symvers $M/symvers
/sbin/depmod -b %{buildroot}/usr -a %{krel}

%posttrans
/usr/bin/kernel-install add %{krel} /usr/lib/modules/%{krel}/vmlinuz || exit $?

%preun
/usr/bin/kernel-install remove %{krel} || :

%files
%dir /usr/lib/modules/%{krel}
/usr/lib/modules/%{krel}/vmlinuz
/usr/lib/modules/%{krel}/dtb/
/usr/lib/modules/%{krel}/System.map
/usr/lib/modules/%{krel}/config
/usr/lib/modules/%{krel}/symvers
/usr/lib/modules/%{krel}/kernel/
/usr/lib/modules/%{krel}/modules.{builtin,builtin.modinfo,order}
# depmod output: kernel-install (50-depmod) creates it on add and deletes it on remove, before rpm removes the
# files; as plain files rpm then warns "remove failed" for each one. %%ghost, as Fedora's kernel does.
%ghost %attr(0644,root,root) /usr/lib/modules/%{krel}/modules.{alias,alias.bin,builtin.alias.bin,builtin.bin,dep,dep.bin,devname,softdep,symbols,symbols.bin,weakdep}

%changelog
* Mon Dec 07 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com>
- Upstream version from CI (up_tag, up_version, up_pre): testing candidates follow new upstream tags.

* Thu Dec 03 2026 lesser-panda <40119257+lesser-panda@users.noreply.github.com> - 7.4.0-0.rc5
- Initial package: v7.4-rc5 + ishtar-kernel patches (display, touch, Wi-Fi, BT, audio, charging, sensors)
