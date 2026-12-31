cask "metrix-bar" do
  version "0.6.6"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "25103330ded4a41116d561ea544e004752f4d24d9557eee96699871e7e5e6e5e"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.6/build-208/macos-arm64/metrix-bar-0.6.6-arm64.dmg"
    end
    on_intel do
      sha256 "44e1b4072b589feeda1e09491a78d4f8d63141e0a473ff71d4fbc35f3616ff8c"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.6/build-208/macos-x86_64/metrix-bar-0.6.6-amd64.dmg"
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
      sha256 "8ab388f46739f113bc84cd82ed89234d236ef1a4110472dff71c3081834718e3"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.6/build-208/linux-arm64/metrix-bar-0.6.6-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "3e1d2e9f577ff1013aff44479f78b276575caa142f948c37f542ef21aa9ec82a"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.6/build-208/linux-x86_64/metrix-bar-0.6.6-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
