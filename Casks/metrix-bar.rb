cask "metrix-bar" do
  version "0.4.2"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "4f449c2be1580b8f6e58588f08985b53f0abd0f2c0ac8afa567f509655573035"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.2/build-106/macos-arm64/metrix-bar-0.4.2-arm64.dmg"
    end
    on_intel do
      sha256 "6b2b3545eec4ae3b5e1814b3b715c51227103b5f843bce05a3b04a6aef9ea192"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.2/build-106/macos-x86_64/metrix-bar-0.4.2-amd64.dmg"
    end

    depends_on macos: :ventura

    app "Metrix.Bar.app"

    zap trash: [
      "~/Library/Application Support/bar.metrix",
      "~/Library/Caches/bar.metrix",
      "~/Library/Preferences/bar.metrix.plist",
      "~/Library/Saved Application State/bar.metrix.savedState",
    ]
  end

  on_linux do
    on_arm do
      sha256 "8b3447f9e766cc777e067aae8693a57f8bb5f9ae6b9f99e86eb788e3c6114a9a"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.2/build-106/linux-arm64/metrix-bar-0.4.2-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "173c232cf1a3dee021436bb6d435630b025b894147f607c573a06f2432ef967b"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.2/build-106/linux-x86_64/metrix-bar-0.4.2-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
