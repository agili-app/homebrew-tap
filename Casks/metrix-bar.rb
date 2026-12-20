cask "metrix-bar" do
  version "0.5.6"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "0b32ec876594bd6a7dd0089bea82eb372f0178a3a5b8cbbfdac0e5699afd3492"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.6/build-148/macos-arm64/metrix-bar-0.5.6-arm64.dmg"
    end
    on_intel do
      sha256 "d7f844b6dcce01c93b0ad52b66d9e637409016bac10b868808b2a3dd4b5613b4"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.6/build-148/macos-x86_64/metrix-bar-0.5.6-amd64.dmg"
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
      sha256 "540dbc6b303ee623124c5a874f9c85682b7605ea3efda0ac9db3d19d2b0b3352"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.6/build-148/linux-arm64/metrix-bar-0.5.6-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "ce99423fa30e1ea5b806c6dde0e01806a6ce322492467c605c072b8fd8cfcf85"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.6/build-148/linux-x86_64/metrix-bar-0.5.6-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
