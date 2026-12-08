cask "metrix-bar" do
  version "0.4.5"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "440886eee2c94459975bf271fbc176c588e2e2e77fb3be0353f565073b7ea86d"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.5/build-122/macos-arm64/metrix-bar-0.4.5-arm64.dmg"
    end
    on_intel do
      sha256 "4fc5fea78f72559d087aad566ff6842687463a410103601192b202506d774d20"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.5/build-122/macos-x86_64/metrix-bar-0.4.5-amd64.dmg"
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
      sha256 "69ccb0b19adb11997cbdc32708acf1dd4e6b436468fc23753a618898bbe4f8fe"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.5/build-122/linux-arm64/metrix-bar-0.4.5-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "f8fc4eca478863d2934504c294b63f936bb7b9db80472da22492a68c78f7a7b5"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.5/build-122/linux-x86_64/metrix-bar-0.4.5-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
