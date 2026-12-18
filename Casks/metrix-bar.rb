cask "metrix-bar" do
  version "0.5.5"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "25dd9db4206fc45b399ac29cb7e20d8460e7c5d284ab394327a3a8831de02652"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.5/build-144/macos-arm64/metrix-bar-0.5.5-arm64.dmg"
    end
    on_intel do
      sha256 "0f7ac8df5f898da0365e50c5fc8a38f85a92c6df907750cb56a3f8acd7397415"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.5/build-144/macos-x86_64/metrix-bar-0.5.5-amd64.dmg"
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
      sha256 "7cdd07541040b6d050715bc85a318f8ce323c5af4255a77c604f36fa6dcd4c73"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.5/build-144/linux-arm64/metrix-bar-0.5.5-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "1a0478b9469fdbb585dce9dececf40afcf7bcecd72c3ddcb7a0a99d033adcbba"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.5/build-144/linux-x86_64/metrix-bar-0.5.5-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
