cask "metrix-bar" do
  version "0.5.2"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "4f53ef1903e64ef1b349b1550f0bf6bb710a8281cf024ec2860c0f71d8905ade"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.2/build-136/macos-arm64/metrix-bar-0.5.2-arm64.dmg"
    end
    on_intel do
      sha256 "668f86aed2e10ff4145350e6eccfb960889403e718dca5b6be590305724693ac"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.2/build-136/macos-x86_64/metrix-bar-0.5.2-amd64.dmg"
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
      sha256 "7f415c4eb1897ba08e53dd15d58b6e164faafa1e7aca21d3d4c80307e86e606b"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.2/build-136/linux-arm64/metrix-bar-0.5.2-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "36311c62f07222866b937e8dbf07dc940373110a3be6ecd908a13064e056679c"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.2/build-136/linux-x86_64/metrix-bar-0.5.2-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
