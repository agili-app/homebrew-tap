cask "metrix-bar" do
  version "0.6.5"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "ca06d17025453fb6b8f0b41283bf668f9c7d2de41f9cf33d3e24fd498099751d"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.5/build-206/macos-arm64/metrix-bar-0.6.5-arm64.dmg"
    end
    on_intel do
      sha256 "b83ec68c89ee63e513c47a8c2d80ed94aa450ed45071fabbb42c9e7c8bb64139"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.5/build-206/macos-x86_64/metrix-bar-0.6.5-amd64.dmg"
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
      sha256 "452cb13c2cb73341f7ab662d3677ec1be4d6038275dd4c6796976cd10f71cf02"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.5/build-206/linux-arm64/metrix-bar-0.6.5-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "3475fe7a7d6b7e36fa70535a8b2cd9978c889268db0f719c683305f0df32ba34"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.5/build-206/linux-x86_64/metrix-bar-0.6.5-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
