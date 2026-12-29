cask "metrix-bar" do
  version "0.6.4"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "5294e6bc5a154c158901ef4937ab5179d15e2d13cc4a1e45480df6a8e5ce06c3"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.4/build-205/macos-arm64/metrix-bar-0.6.4-arm64.dmg"
    end
    on_intel do
      sha256 "51776330178bcaf186e403d0735c275d82e231bd04d31f7b07cd7cf67d5152c4"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.4/build-205/macos-x86_64/metrix-bar-0.6.4-amd64.dmg"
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
      sha256 "f25b085c91a406697242f7ef082e121d04f92ee4fc68c40d2572e094f5d866cb"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.4/build-205/linux-arm64/metrix-bar-0.6.4-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "3514eb9d3851af1d9f933f371b47adb02a84bfb9d0a58d478bdda21155f0b3b7"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.6.4/build-205/linux-x86_64/metrix-bar-0.6.4-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
