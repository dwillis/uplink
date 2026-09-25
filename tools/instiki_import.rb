# frozen_string_literal: true
#
# Import the Uplink wiki manifest (src/export_wiki.py output) into Instiki.
#
# Run from inside your Instiki checkout, with its environment loaded:
#
#   RAILS_ENV=production bundle exec rails runner /path/to/uplink/tools/instiki_import.rb /path/to/uplink/wiki
#
# (the wiki directory can also come from the UPLINK_WIKI_DIR environment
# variable). Creates the "uplink" web if it doesn't exist, then, for each
# manifest page, in manifest order (entities first, so article links to
# tools/people/organizations resolve as real pages rather than red links):
#
#   missing page              -> created
#   identical content         -> skipped
#   previously imported       -> revised (revision history kept)
#   hand-edited since import  -> skipped and reported, never clobbered
#
# Every import revision is authored "Uplink Import"; a page whose latest
# revision has any other author is treated as yours. Pages are never deleted.
#
# The import also drops Instiki's render caches when it finishes. Instiki
# parks each save-time render in a read-once cache file (tmp/cache/...), and
# the import order can't match link dependency order (issue pages link to
# their articles, which are imported after them), so an issue page's cached
# render shows those articles as wanted pages until the cache is dropped.
# Action-cache entries are expired too: cache sweeping on revision needs a
# controller binding, which `rails runner` doesn't have.
#
# One-time setup notes: Instiki 0.40+ (github.com/parasew/instiki), Ruby
# 3.3.1+ / 3.4.x recommended (Ruby 3.3.0 specifically cannot parse Rails 8.1),
# `bundle install` in the Instiki checkout, default SQLite storage, bundled
# server on port 2500. The checkout ships db/production.db.sqlite3 and its
# server boots in the production environment, so import with
# RAILS_ENV=production -- a bare `rails runner` imports into a development
# database the server never reads. On a completely fresh Instiki the system
# password is the default "instiki" until you change it via the web UI.

require "fileutils"

WEB_NAME = "Uplink Archive"
WEB_ADDRESS = "uplink"
IMPORT_AUTHOR = "Uplink Import"

# Rendering at save time goes through UrlGenerator, which duck-types a
# controller for its url_for. There is no controller in `rails runner`, so
# hand it one that generates URLs from the real route set, with a
# hand-built fallback if route recognition ever comes up short.
class RunnerUrlController
  include Rails.application.routes.url_helpers

  def default_url_options
    {}
  end

  def url_for(options = {})
    super
  rescue StandardError
    web = options[:web] || options["web"]
    action = options[:action] || options["action"] || "show"
    id = options[:id] || options["id"]
    "/#{web}/#{action}/#{CGI.escape(id.to_s).gsub('+', '%20')}"
  end
end

wiki_dir = ARGV[0] || ENV["UPLINK_WIKI_DIR"]
abort "usage: bundle exec rails runner instiki_import.rb <uplink-repo>/wiki" if wiki_dir.to_s.empty?

manifest_path = File.join(wiki_dir, "manifest.json")
abort "no manifest.json under #{wiki_dir} -- run `uv run python src/export_wiki.py` first" unless File.exist?(manifest_path)

entries = JSON.parse(File.read(manifest_path))
db_path = begin
  ActiveRecord::Base.connection_db_config.database
rescue StandardError
  "?"
end
puts "manifest: #{entries.length} pages from #{manifest_path}"
puts "instiki:  #{Rails.env} environment, database #{db_path}"
unless Rails.env == "production"
  puts "note:     ./instiki serves production by default -- start it with the same"
  puts "          RAILS_ENV, or re-run the import with RAILS_ENV=production"
end

PageRenderer.setup_url_generator(UrlGenerator.new(RunnerUrlController.new))

wiki = Wiki.new
web = Web.find_by_address(WEB_ADDRESS) || wiki.create_web(WEB_NAME, WEB_ADDRESS)
unless web.brackets_only.to_i == 1
  web.update!(brackets_only: 1)
  puts "web: brackets-only links on (no stray CamelCase links in article text)"
end
unless web.markup.to_s == "markdownMML"
  web.update!(markup: "markdownMML")
  puts "web: markup set to markdownMML"
end

created = 0
revised = 0
unchanged = 0
hand_edited = []

entries.each_with_index do |entry, index|
  name = entry["name"]
  content = entry["content"]
  page = wiki.read_page(WEB_ADDRESS, name)
  if page.nil?
    wiki.write_page(WEB_ADDRESS, name, content, Time.now,
                    Author.new(IMPORT_AUTHOR, "127.0.0.1"), PageRenderer.new)
    created += 1
  elsif (current = page.current_revision) && current.content == content
    unchanged += 1
  elsif current && current.author.to_s != IMPORT_AUTHOR
    hand_edited << name
  else
    wiki.revise_page(WEB_ADDRESS, name, name, content, Time.now,
                     Author.new(IMPORT_AUTHOR, "127.0.0.1"), PageRenderer.new)
    revised += 1
  end
  puts "  #{index + 1}/#{entries.length}..." if (index + 1) % 500 == 0
end

# Drop the render caches (see header): pages saved early in the import link to
# pages saved later, and their save-time renders must not survive to display.
one_shot = Dir.glob(File.join(Rails.root.to_s, "tmp", "cache", "#{WEB_NAME}_*.cache"))
FileUtils.rm_f(one_shot)
action_cache_entries = Dir.glob(File.join(Rails.root.to_s, "cache", "*"))
FileUtils.rm_rf(action_cache_entries)
puts
puts "caches:    dropped #{one_shot.length} one-shot page renders, " \
     "expired #{action_cache_entries.length} action-cache entries"

puts
puts "created:     #{created}"
puts "revised:     #{revised}"
puts "unchanged:   #{unchanged}"
puts "hand-edited: #{hand_edited.length} (skipped)"
hand_edited.first(20).each { |name| puts "  #{name}" }
puts "  ...and #{hand_edited.length - 20} more" if hand_edited.length > 20