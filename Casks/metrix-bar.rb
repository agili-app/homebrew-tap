cask "metrix-bar" do
  version "0.4.1"

  name "Metrix.Bar"
  desc "A minimal menu bar metrics monitor"
  homepage "https://metrix.bar"

  auto_updates true

  on_macos do
    on_arm do
      sha256 "8599ecccbb45d2be828c7f0616c8f145f7d1d5a374cdd38031cfa8efd2149131"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.1/build-102/macos-arm64/metrix-bar-0.4.1-arm64.dmg"
    end
    on_intel do
      sha256 "d6f371e71ea0e63e8902499b329f508ade07b3be4f4c25f93cc89859188a3412"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.1/build-102/macos-x86_64/metrix-bar-0.4.1-amd64.dmg"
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
      sha256 "b2a3851c973143d867f356382fc72846bdc341639f01e5d49929c121a336fc18"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.1/build-102/linux-arm64/metrix-bar-0.4.1-linux-arm64.tar.gz"
    end
    on_intel do
      sha256 "51d07cdef3e654885ac466926ee0bf2082058b57d00c028304b43cb4e252c734"
      url "https://downloads.agili.app/stable/metrix-bar/releases/0.4.1/build-102/linux-x86_64/metrix-bar-0.4.1-linux-amd64.tar.gz"
    end

    binary "metrix-bar"
  end
end
