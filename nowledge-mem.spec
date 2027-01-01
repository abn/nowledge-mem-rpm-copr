Name:           nowledge-mem
Version:        0.10.147
Release:        1%{?dist}
Summary:        Personal memory and context management system (Metapackage)

License:        Proprietary
URL:            https://download-mem.nowledge.co
Source0:        %{name}-%{version}.tar.gz

ExclusiveArch:  x86_64
AutoReqProv:    no
%global debug_package %{nil}
%global __brp_strip_comment_note %{nil}
%global __brp_strip %{nil}
%global __brp_strip_lto %{nil}

BuildRequires:  cpio
BuildRequires:  rpm
BuildRequires:  systemd-rpm-macros
BuildRequires:  curl
%{!?_sysusersdir: %global _sysusersdir %{_prefix}/lib/sysusers.d}

Provides:       nmem = %{version}-%{release}

Requires:       nowledge-mem-desktop = %{version}-%{release}
Requires:       nowledge-mem-server = %{version}-%{release}
Requires:       nowledge-mem-cli = %{version}-%{release}

%description
Meta-package for Nowledge Mem that installs the desktop GUI client (nowledge-mem-desktop),
CLI tools (nowledge-mem-cli), and local backend server (nowledge-mem-server).

%package cli
Summary:        Nowledge Mem command-line tools
AutoReqProv:    no
Provides:       nmem-cli = %{version}-%{release}

%description cli
Command-line interface (nmem) for Nowledge Mem. Includes nmem-tui when shipped upstream.

%package desktop
Summary:        Nowledge Mem Desktop GUI client
AutoReqProv:    no
Provides:       browse-now = %{version}-%{release}
Provides:       nmem-desktop = %{version}-%{release}
Requires:       nowledge-mem-cli = %{version}-%{release}
%if 0%{?suse_version}
Requires:       (libgtk-3-0 or gtk3)
Requires:       (libwebkit2gtk-4_1-0 or libwebkit2gtk-4_0-0 or webkit2gtk4.1)
Requires:       (libayatana-appindicator3-1 or libappindicator3-1 or libayatana-appindicator3)
Requires:       (libsoup-3_0-0 or libsoup3)
%elif 0%{?rhel} && 0%{?rhel} < 9
Requires:       gtk3
Requires:       webkit2gtk3
Requires:       libappindicator-gtk3
Requires:       libsoup
%else
Requires:       gtk3
Requires:       (webkit2gtk4.1 or webkit2gtk4.0 or webkit2gtk3)
Requires:       (libayatana-appindicator3 or libappindicator-gtk3)
Requires:       (libsoup3 or libsoup)
%endif
Suggests:       nowledge-mem-server = %{version}-%{release}

%description desktop
Desktop GUI client for Nowledge Mem and browser integration helper (browse-now).
Connects to a local or remote Nowledge Mem server.

%package server
Summary:        Nowledge Mem backend server daemon
AutoReqProv:    no
Provides:       nmem-server = %{version}-%{release}
%if 0%{?suse_version}
Requires:       (libgomp1 or libgomp)
%else
Requires:       libgomp
%endif
%{?systemd_requires}

%description server
Headless server daemon (nmem-server) for Nowledge Mem. Includes systemd system and user unit files.
Can be installed standalone on headless servers or remote hosts without desktop GUI dependencies.

%prep
%setup -q -c -T
RPM_FILE=""
for f in \
    "/sources/build/x86_64-unknown-linux-gnu.rpm" \
    "/sources/x86_64-unknown-linux-gnu.rpm" \
    "%{_sourcedir}/x86_64-unknown-linux-gnu.rpm" \
    "%{SOURCE0}"; do
    if [ -f "$f" ] && rpm2cpio "$f" >/dev/null 2>&1; then
        RPM_FILE="$f"
        break
    fi
done

if [ -n "$RPM_FILE" ]; then
    echo "Extracting RPM from: $RPM_FILE"
    rpm2cpio "$RPM_FILE" | cpio -idmv
else
    echo "Downloading upstream binary RPM..."
    curl -L -o upstream.rpm https://download-mem.nowledge.co/app/%{version}/x86_64-unknown-linux-gnu.rpm
    rpm2cpio upstream.rpm | cpio -idmv
fi

%build
# Pre-compiled binary package; no build step required.

%install
rm -rf %{buildroot}
mkdir -p %{buildroot}/usr/bin
mkdir -p %{buildroot}/usr/lib
mkdir -p %{buildroot}/usr/share/applications
mkdir -p %{buildroot}/usr/share/icons
mkdir -p %{buildroot}%{_unitdir}
mkdir -p %{buildroot}%{_userunitdir}

cp -a usr/bin/* %{buildroot}/usr/bin/ 2>/dev/null || true
cp -a "usr/lib/Nowledge Mem" %{buildroot}/usr/lib/
cp -a usr/share/applications/* %{buildroot}/usr/share/applications/ 2>/dev/null || true
cp -a usr/share/icons/* %{buildroot}/usr/share/icons/ 2>/dev/null || true

# Keep the public entry point stable while the desktop app selects the renderer.
if [ -f "%{buildroot}/usr/bin/nowledge-mem" ]; then
    mkdir -p "%{buildroot}/usr/libexec"
    mv "%{buildroot}/usr/bin/nowledge-mem" "%{buildroot}/usr/libexec/nowledge-mem"
    cat << 'EOF' > "%{buildroot}/usr/bin/nowledge-mem"
#!/bin/sh
# Preserve the same WebKit environment as a direct autostart launch.
exec /usr/libexec/nowledge-mem "$@"
EOF
    chmod 755 "%{buildroot}/usr/bin/nowledge-mem"
else
    # A missing desktop binary makes the desktop package useless; fail the
    # build rather than ship a broken .desktop launcher and a missing binary.
    echo "nowledge-mem.spec: upstream desktop binary missing at %{buildroot}/usr/bin/nowledge-mem" >&2
    exit 1
fi

# Symlink binaries into /usr/bin
if [ -f "%{buildroot}/usr/lib/Nowledge Mem/_up_/rust-backend/nmem" ]; then
    ln -sf "/usr/lib/Nowledge Mem/_up_/rust-backend/nmem" %{buildroot}/usr/bin/nmem
fi
# Keep nmem mandatory and include the optional TUI and its link together.
echo /usr/bin/nmem > cli.files
if [ -f "%{buildroot}/usr/lib/Nowledge Mem/_up_/rust-backend/nmem-tui" ]; then
    ln -sf "/usr/lib/Nowledge Mem/_up_/rust-backend/nmem-tui" %{buildroot}/usr/bin/nmem-tui
    echo /usr/bin/nmem-tui >> cli.files
    echo '"/usr/lib/Nowledge Mem/_up_/rust-backend/nmem-tui"' >> cli.files
fi
if [ -f "%{buildroot}/usr/lib/Nowledge Mem/_up_/rust-backend/browse-now" ]; then
    ln -sf "/usr/lib/Nowledge Mem/_up_/rust-backend/browse-now" %{buildroot}/usr/bin/browse-now
fi
if [ -f "%{buildroot}/usr/lib/Nowledge Mem/_up_/rust-backend/nmem-server" ]; then
    ln -sf "/usr/lib/Nowledge Mem/_up_/rust-backend/nmem-server" %{buildroot}/usr/bin/nmem-server
fi

# Remove redundant /usr/share/nowledge-mem script folder if present
rm -rf %{buildroot}/usr/share/nowledge-mem

# Install sysusers configuration
mkdir -p %{buildroot}%{_sysusersdir}
cat << 'EOF' > %{buildroot}%{_sysusersdir}/nowledge-mem.conf
u nowledge - "Nowledge Mem daemon" /var/lib/nowledge-mem /usr/sbin/nologin
EOF

# Install systemd System Service Unit
cat << 'EOF' > %{buildroot}%{_unitdir}/nowledge-mem.service
[Unit]
Description=Nowledge Mem Server Daemon
After=network.target

[Service]
Type=simple
User=nowledge
Group=nowledge
ExecStart=/usr/bin/nmem-server
Restart=always
RestartSec=5
EnvironmentFile=-/etc/default/nowledge-mem
StateDirectory=nowledge-mem
CacheDirectory=nowledge-mem
ConfigurationDirectory=nowledge-mem

[Install]
WantedBy=multi-user.target
EOF
ln -sf nowledge-mem.service %{buildroot}%{_unitdir}/nmem-server.service

# Install systemd User Service Unit
cat << 'EOF' > %{buildroot}%{_userunitdir}/nowledge-mem.service
[Unit]
Description=Nowledge Mem Server Daemon (User Service)
After=network.target

[Service]
Type=simple
ExecStart=/usr/bin/nmem-server
Restart=always
RestartSec=5
StateDirectory=nowledge-mem
CacheDirectory=nowledge-mem
ConfigurationDirectory=nowledge-mem

[Install]
WantedBy=default.target
EOF
ln -sf nowledge-mem.service %{buildroot}%{_userunitdir}/nmem-server.service

# Dynamically package server files including optional/experimental server operator binaries and manifests
echo "/usr/bin/nmem-server" > %{_builddir}/server.files
echo "/usr/bin/nmem-server" > server.files
for filepath in "%{buildroot}/usr/lib/Nowledge Mem/_up_/rust-backend/"*-operator "%{buildroot}/usr/lib/Nowledge Mem/_up_/rust-backend/"*-manifest.json; do
    if [ -e "$filepath" ]; then
        relpath="${filepath#%{buildroot}}"
        echo "\"$relpath\"" >> %{_builddir}/server.files
        echo "\"$relpath\"" >> server.files
    fi
done

%post desktop
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor 2>/dev/null || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q 2>/dev/null || true
fi

%postun desktop
if command -v gtk-update-icon-cache >/dev/null 2>&1; then
    gtk-update-icon-cache -q -t -f /usr/share/icons/hicolor 2>/dev/null || true
fi
if command -v update-desktop-database >/dev/null 2>&1; then
    update-desktop-database -q 2>/dev/null || true
fi

%post server
%systemd_post nowledge-mem.service

%preun server
%systemd_preun nowledge-mem.service

%postun server
%systemd_postun_with_restart nowledge-mem.service

%files
# Metapackage contains no files directly

%files cli -f cli.files
%dir "/usr/lib/Nowledge Mem"
%dir "/usr/lib/Nowledge Mem/_up_"
%dir "/usr/lib/Nowledge Mem/_up_/rust-backend"
"/usr/lib/Nowledge Mem/_up_/rust-backend/nmem"

%files desktop
/usr/bin/nowledge-mem
/usr/libexec/nowledge-mem
/usr/bin/browse-now
%dir "/usr/lib/Nowledge Mem"
%dir "/usr/lib/Nowledge Mem/_up_"
%dir "/usr/lib/Nowledge Mem/_up_/rust-backend"
"/usr/lib/Nowledge Mem/_up_/rust-backend/browse-now"
"/usr/share/applications/Nowledge Mem.desktop"
/usr/share/icons/hicolor/*/*/*

%files server -f server.files
%{_sysusersdir}/nowledge-mem.conf
%{_unitdir}/nowledge-mem.service
%{_unitdir}/nmem-server.service
%{_userunitdir}/nowledge-mem.service
%{_userunitdir}/nmem-server.service
%dir "/usr/lib/Nowledge Mem"
%dir "/usr/lib/Nowledge Mem/_up_"
%dir "/usr/lib/Nowledge Mem/_up_/rust-backend"
"/usr/lib/Nowledge Mem/_up_/rust-backend/nmem-server"
"/usr/lib/Nowledge Mem/_up_/rust-backend/libpdfium.so"
"/usr/lib/Nowledge Mem/_up_/rust-backend/cloudflared"
"/usr/lib/Nowledge Mem/_up_/rust-backend/web-dist"
"/usr/lib/Nowledge Mem/_up_/rust-backend/nmem-legacy-graph-reader"
"/usr/lib/Nowledge Mem/_up_/rust-backend/.gitkeep"

%changelog
* Fri Jan 01 2027 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.147 (github-
  actions[bot]@users.noreply.github.com)

* Wed Dec 30 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.146-2
- fix(cli): package the optional TUI only when present upstream
  (weyl.gu@gmail.com)
- fix(desktop): preserve WebKit renderer selection across launch paths
  (weyl.gu@gmail.com)

* Tue Dec 29 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.146 (github-
  actions[bot]@users.noreply.github.com)

* Fri Dec 25 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.145 (github-
  actions[bot]@users.noreply.github.com)

* Thu Dec 24 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.144 (github-
  actions[bot]@users.noreply.github.com)

* Mon Dec 21 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.143 (github-
  actions[bot]@users.noreply.github.com)

* Sat Dec 19 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.142 (github-
  actions[bot]@users.noreply.github.com)

* Thu Dec 17 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.141 (github-
  actions[bot]@users.noreply.github.com)

* Wed Dec 16 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.140 (github-
  actions[bot]@users.noreply.github.com)

* Wed Dec 16 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.139 (github-
  actions[bot]@users.noreply.github.com)

* Tue Dec 15 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.138 (github-
  actions[bot]@users.noreply.github.com)

* Sun Dec 13 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.137 (github-
  actions[bot]@users.noreply.github.com)

* Fri Dec 11 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.136 (github-
  actions[bot]@users.noreply.github.com)

* Thu Dec 10 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.135 (github-
  actions[bot]@users.noreply.github.com)

* Wed Dec 09 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.133 (github-
  actions[bot]@users.noreply.github.com)

* Tue Dec 08 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.132 (github-
  actions[bot]@users.noreply.github.com)

* Mon Dec 07 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.131 (github-
  actions[bot]@users.noreply.github.com)

* Sun Dec 06 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.130 (github-
  actions[bot]@users.noreply.github.com)

* Fri Dec 04 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.129 (github-
  actions[bot]@users.noreply.github.com)

* Thu Dec 03 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.128 (github-
  actions[bot]@users.noreply.github.com)

* Tue Dec 01 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.127 (github-
  actions[bot]@users.noreply.github.com)

* Mon Nov 30 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.126 (github-
  actions[bot]@users.noreply.github.com)

* Fri Nov 27 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.125 (github-
  actions[bot]@users.noreply.github.com)

* Thu Nov 26 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.124 (github-
  actions[bot]@users.noreply.github.com)

* Wed Nov 25 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.123-2
- fix: transparent DMA-BUF wrapper for desktop app (arun.neelicattu@gmail.com)

* Tue Nov 24 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.123 (github-
  actions[bot]@users.noreply.github.com)

* Sat Nov 21 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.122 (github-
  actions[bot]@users.noreply.github.com)

* Thu Nov 19 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.121 (github-
  actions[bot]@users.noreply.github.com)

* Mon Nov 16 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.120 (github-
  actions[bot]@users.noreply.github.com)

* Sat Nov 14 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.119 (github-
  actions[bot]@users.noreply.github.com)

* Thu Nov 12 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.118 (github-
  actions[bot]@users.noreply.github.com)

* Tue Nov 10 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.117 (github-
  actions[bot]@users.noreply.github.com)

* Sat Nov 07 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.116 (github-
  actions[bot]@users.noreply.github.com)

* Fri Nov 06 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.115 (github-
  actions[bot]@users.noreply.github.com)

* Thu Nov 05 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.114 (github-
  actions[bot]@users.noreply.github.com)

* Tue Nov 03 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.113 (github-
  actions[bot]@users.noreply.github.com)

* Sun Nov 01 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.112 (github-
  actions[bot]@users.noreply.github.com)

* Fri Oct 30 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.111 (github-
  actions[bot]@users.noreply.github.com)

* Wed Oct 28 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.110 (github-
  actions[bot]@users.noreply.github.com)

* Tue Oct 27 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.109 (github-
  actions[bot]@users.noreply.github.com)

* Mon Oct 26 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.108 (github-
  actions[bot]@users.noreply.github.com)

* Sun Oct 25 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.107-1
- chore: bump version to 0.10.107 (arun.neelicattu@gmail.com)
- Fix: add nmem-legacy-graph-reader to %%files server
  (arun.neelicattu@gmail.com)

* Fri Oct 23 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.106 (github-
  actions[bot]@users.noreply.github.com)

* Wed Oct 21 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.105 (github-
  actions[bot]@users.noreply.github.com)

* Tue Oct 20 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.104 (github-
  actions[bot]@users.noreply.github.com)

* Fri Oct 16 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.103 (github-
  actions[bot]@users.noreply.github.com)

* Thu Oct 15 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.102 (github-
  actions[bot]@users.noreply.github.com)

* Tue Oct 13 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.101 (github-
  actions[bot]@users.noreply.github.com)

* Mon Oct 12 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.100 (github-
  actions[bot]@users.noreply.github.com)

* Sun Oct 11 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.99-2
- fix(server): avoid empty server files manifest when operators are missing
  (arun.neelicattu@gmail.com)

* Sat Oct 10 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.99 (github-actions[bot]@users.noreply.github.com)

* Fri Oct 09 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.98 (github-actions[bot]@users.noreply.github.com)

* Thu Oct 08 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.97 (github-actions[bot]@users.noreply.github.com)

* Tue Oct 06 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.96 (github-actions[bot]@users.noreply.github.com)

* Sat Oct 03 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.95 (github-actions[bot]@users.noreply.github.com)

* Tue Sep 29 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.91 (github-actions[bot]@users.noreply.github.com)

* Sat Sep 26 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.89 (github-actions[bot]@users.noreply.github.com)

* Fri Sep 25 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.88 (github-actions[bot]@users.noreply.github.com)

* Fri Sep 25 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.87 (github-actions[bot]@users.noreply.github.com)

* Thu Sep 24 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.86 (github-actions[bot]@users.noreply.github.com)

* Tue Sep 22 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.85 (github-actions[bot]@users.noreply.github.com)

* Tue Sep 22 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.84-2
- fix(server): dynamically package optional experimental server operators
  (arun.neelicattu@gmail.com)

* Mon Sep 21 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.84 (github-actions[bot]@users.noreply.github.com)

* Sat Sep 19 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.83 (github-actions[bot]@users.noreply.github.com)

* Tue Sep 15 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.82 (github-actions[bot]@users.noreply.github.com)

* Fri Sep 11 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.81 (github-actions[bot]@users.noreply.github.com)

* Wed Sep 09 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.80-2
- fix(server): package nmem-skein-operator and skein-build-manifest.json
  (arun.neelicattu@gmail.com)

* Wed Sep 09 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.80 (github-actions[bot]@users.noreply.github.com)

* Sat Sep 05 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.78 (github-actions[bot]@users.noreply.github.com)

* Thu Sep 03 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.77 (github-actions[bot]@users.noreply.github.com)

* Tue Sep 01 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.76 (github-actions[bot]@users.noreply.github.com)

* Mon Aug 31 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.75 (github-actions[bot]@users.noreply.github.com)

* Sat Aug 29 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.74 (github-actions[bot]@users.noreply.github.com)

* Thu Aug 27 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.73 (github-actions[bot]@users.noreply.github.com)

* Thu Aug 27 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.72-2
- 

* Thu Aug 27 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.72 (github-actions[bot]@users.noreply.github.com)

* Wed Aug 26 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.70 (github-actions[bot]@users.noreply.github.com)

* Tue Aug 25 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.68-5
- fix(spec): declare BuildRequires curl for minimal chroots
  (arun.neelicattu@gmail.com)

* Tue Aug 25 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.68-4
- fix(spec): use git archive as Source0 to produce valid lightweight SRPM
  (arun.neelicattu@gmail.com)

* Tue Aug 25 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.68-3
- feat(copr): support nosrc.rpm artifacts in dispatch
  (arun.neelicattu@gmail.com)
- feat(spec): exclude upstream binary from srpm (arun.neelicattu@gmail.com)

* Tue Aug 25 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.68-2
- feat(server): add sysusers and run as nowledge (arun.neelicattu@gmail.com)
- feat(systemd): add directory directives to service
  (arun.neelicattu@gmail.com)
- feat(server): require libgomp for openmp embeddings
  (arun.neelicattu@gmail.com)
- feat(cli): add /usr/bin/nmem-tui symlink (arun.neelicattu@gmail.com)

* Tue Aug 25 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.68 (github-actions[bot]@users.noreply.github.com)

* Fri Aug 21 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.67-2
- fix(spec): add libpdfium back to server files section
  (arun.neelicattu@gmail.com)

* Fri Aug 21 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.67 (github-actions[bot]@users.noreply.github.com)

* Thu Aug 20 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.66-2
- fix(spec): remove libpdfium and disable brp-strip hooks for paths with spaces
  (arun.neelicattu@gmail.com)
- docs: remove libpdfium reference from server package descriptions
  (arun.neelicattu@gmail.com)

* Thu Aug 20 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.66 (github-actions[bot]@users.noreply.github.com)

* Wed Aug 19 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.65 (github-actions[bot]@users.noreply.github.com)

* Sun Aug 16 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.64 (github-actions[bot]@users.noreply.github.com)

* Sat Aug 15 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.63 (github-actions[bot]@users.noreply.github.com)

* Thu Aug 13 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.62 (github-actions[bot]@users.noreply.github.com)

* Thu Aug 13 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.61 (github-actions[bot]@users.noreply.github.com)
- fix(ci): split workflow into check-update and release-tag jobs to resolve
  missing python3 in raw container (arun.neelicattu@gmail.com)
- ci: check version before dnf install, run every 4 hours, and add COPR
  installation docs (arun.neelicattu@gmail.com)

* Wed Aug 12 2026 github-actions[bot] <github-actions[bot]@users.noreply.github.com>
- chore: bump version to 0.10.59 (github-actions[bot]@users.noreply.github.com)
- docs: add AGENTS.md, manage-rpm-packaging skill, and auto-detect container
  engine in Makefile (arun.neelicattu@gmail.com)
- Bump actions/checkout from 4 to 7 in the github-actions group
  (49699333+dependabot[bot]@users.noreply.github.com)
- ci: configure git safe directory and identity prior to checkout step
  (arun.neelicattu@gmail.com)
- ci: add dependabot configuration for weekly grouped actions updates
  (arun.neelicattu@gmail.com)
- ci: use fedora:latest container and install git and tito prior to checkout
  (arun.neelicattu@gmail.com)
- Update README with 4-subpackage layout, Provides aliases, systemd service
  management, and distro support (arun.neelicattu@gmail.com)

* Wed Aug 12 2026 Arun Babu Neelicattu <arun.neelicattu@gmail.com> 0.10.56-5
- Add systemd system and user unit files

