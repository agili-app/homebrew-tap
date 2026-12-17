cask "metrix-bar" do
  version "0.5.4"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "71896ec60664c1bdbbb69eba6ca1026b7472715ced15eff2b95c2047f1bed4c2"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.4/build-142/macos-arm64/metrix-bar-0.5.4-arm64.dmg"
    end
    on_intel do
      sha256 "d1ae3c8b8e135fae0de3640c11e7db2a5e7733c06b9e64a09b6dbf8b479ccb59"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.4/build-142/macos-x86_64/metrix-bar-0.5.4-amd64.dmg"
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
      sha256 "a9b116cb8a19e4e350e2db80a1a8e33a0d7402105c3a785fea8deb5812fbfe17"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.4/build-142/linux-arm64/metrix-bar-0.5.4-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "0dd8c7c38f7cdece637c84f17c3932e00aba6df1ac9f7774cece462f76ae3818"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.5.4/build-142/linux-x86_64/metrix-bar-0.5.4-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
