cask "metrix-bar" do
  version "0.5.3"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "2ae2217f26fb87f956266ecd9341f41d17c2097d9428679423a0528a6718fa74"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.3/build-137/macos-arm64/metrix-bar-0.5.3-arm64.dmg"
    end
    on_intel do
      sha256 "f6321a6a8432e9b99f786e1a2e8c5ce30f2053b6e8785f75101c98a4d9824053"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.3/build-137/macos-x86_64/metrix-bar-0.5.3-amd64.dmg"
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
      sha256 "01166b66fa86c0d786d5508c10f41bfb66ddf373f3dd055c7e6ee6f9093dddfa"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.3/build-137/linux-arm64/metrix-bar-0.5.3-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "e05f7570613f6dfa632294ff4666b418fc49c49373c66e375d525b6aac95a8fd"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.3/build-137/linux-x86_64/metrix-bar-0.5.3-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
