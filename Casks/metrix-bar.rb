cask "metrix-bar" do
  version "0.6.0"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "1338d5162266da82a2027381168c7e725811352fdb5417cfa865dd4cc7cd5d13"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.0/build-152/macos-arm64/metrix-bar-0.6.0-arm64.dmg"
    end
    on_intel do
      sha256 "8d9ce3dd3d4c3a76c354a65e49728c027b98035bb5d9ec15f91eb34046738d7a"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.0/build-152/macos-x86_64/metrix-bar-0.6.0-amd64.dmg"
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
      sha256 "149a98f5dd50298797a51c76d4b65023b67b12368c5e063aceee23155620f139"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.0/build-152/linux-arm64/metrix-bar-0.6.0-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "3e2754d9e5999d41475a5b51d1ed4306f723d8ca932c5941b4ce58246328ab66"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.0/build-152/linux-x86_64/metrix-bar-0.6.0-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
