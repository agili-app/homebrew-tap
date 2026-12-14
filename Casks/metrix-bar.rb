cask "metrix-bar" do
  version "0.5.1"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "b2bd442b679a10aedc9e2b4bf4379226829c0dc8ddd9fc87f3954e94806f1f30"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.1/build-133/macos-arm64/metrix-bar-0.5.1-arm64.dmg"
    end
    on_intel do
      sha256 "4cf04164828ce6aea282502344dbdfee7848f0e5752113b38c4f6389b2c5073c"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.1/build-133/macos-x86_64/metrix-bar-0.5.1-amd64.dmg"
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
      sha256 "5b17c2078b687c1125a0463fca5f90e670949c6c1ba9673a5abf5e4ad5860207"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.1/build-133/linux-arm64/metrix-bar-0.5.1-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "270ce0cf6a722d145661ad9b020feac6610d30b66c01bc6a303e82b5c5aa3782"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.1/build-133/linux-x86_64/metrix-bar-0.5.1-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
