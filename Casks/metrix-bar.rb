cask "metrix-bar" do
  version "0.6.1"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "f1da5c08ba7cab7dedb8ad8076fe135bc69b58b74697f0debee6ad86f75ceeac"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.1/build-158/macos-arm64/metrix-bar-0.6.1-arm64.dmg"
    end
    on_intel do
      sha256 "73761b3bc626fe449a6ef2ca4591915a67138a30d3c36cda56ef5ed789ea3bf7"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.1/build-158/macos-x86_64/metrix-bar-0.6.1-amd64.dmg"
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
      sha256 "2a22eb233d16eb1ca83301fb4b2fe24b8fbe71515382a5896e15ee8b5ae61774"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.1/build-158/linux-arm64/metrix-bar-0.6.1-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "f247e22d1a50aea29be780faf043f8a1206c299b4003acca184c0306ac2c53ea"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.1/build-158/linux-x86_64/metrix-bar-0.6.1-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
