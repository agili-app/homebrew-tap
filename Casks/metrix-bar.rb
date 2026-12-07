cask "metrix-bar" do
  version "0.4.4"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "1b676c085ca8bf3f5167ef3d1f30e105c5b74150bc620175824f86815b717f32"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.4/build-115/macos-arm64/metrix-bar-0.4.4-arm64.dmg"
    end
    on_intel do
      sha256 "2620e6257c654067922bdc52d8d042bcbbefcd8304dc8f7bcf623c512684c0d7"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.4/build-115/macos-x86_64/metrix-bar-0.4.4-amd64.dmg"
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
      sha256 "56fe8bcc49522a1e1f671b08943a5a87e89403869dfc23160a8a1ea2c4d353c8"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.4/build-115/linux-arm64/metrix-bar-0.4.4-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "22464ca4669f08654ecede4e85245f5d4e38cea8b43213a7c8ff354ff5d474bb"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.4/build-115/linux-x86_64/metrix-bar-0.4.4-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
