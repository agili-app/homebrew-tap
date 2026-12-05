cask "metrix-bar" do
  version "0.4.3"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "eaf1afb4f8c165c789339c996fbbff7b5fb07a4e92cb018065ae8712e50d034d"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.3/build-109/macos-arm64/metrix-bar-0.4.3-arm64.dmg"
    end
    on_intel do
      sha256 "20737455c589cf9d742801d1f9b9eb62bb69a7335e32c80ea6451e64d868685f"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.3/build-109/macos-x86_64/metrix-bar-0.4.3-amd64.dmg"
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
      sha256 "3d791b3faf83e2d1a3acdf8d3fc56ba3723ea06134a27475ccbec0549f6217b1"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.3/build-109/linux-arm64/metrix-bar-0.4.3-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "1ef2efeea0ed0efd6281148a7cca5c1a7aa86f671574492505cd0111180383b7"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.3/build-109/linux-x86_64/metrix-bar-0.4.3-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
