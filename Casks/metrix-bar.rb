cask "metrix-bar" do
  version "0.4.6"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "f0bae48524d162b071eac37adb61f8de20fe9b8b8b23a3ee39e755b134b32aaa"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.6/build-125/macos-arm64/metrix-bar-0.4.6-arm64.dmg"
    end
    on_intel do
      sha256 "81899b04a7825756665281b101cfe95bd34db88f436be2a01d53ea4f4f876ab4"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.6/build-125/macos-x86_64/metrix-bar-0.4.6-amd64.dmg"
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
      sha256 "d931808da9798481a94f7fbbc1bbf0f9f565f78498a89f83e6ca73c5f5870da8"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.6/build-125/linux-arm64/metrix-bar-0.4.6-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "33aa29061ac35b8127a675843c8e4a06583cf1474c468cb807864b2e20527866"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.6/build-125/linux-x86_64/metrix-bar-0.4.6-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
