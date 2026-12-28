cask "metrix-bar" do
  version "0.6.3"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "da285a8f68e0adfa159fd350114f5003166b86be0047601e2a512feca41a1c8f"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.3/build-203/macos-arm64/metrix-bar-0.6.3-arm64.dmg"
    end
    on_intel do
      sha256 "383201539ec1dd9812497cf43bdca7f5d9e6405f1441b9a4d4b2742599335250"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.3/build-203/macos-x86_64/metrix-bar-0.6.3-amd64.dmg"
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
      sha256 "38f37d19c1932fd7695eeb44fb0b7d2907b9bb160c0e4b8ec247075b963ce9ac"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.3/build-203/linux-arm64/metrix-bar-0.6.3-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "5267d21391ef483c5a8d670863b45061f459fd272d5cc29fcf9349e53dc29a73"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.3/build-203/linux-x86_64/metrix-bar-0.6.3-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
