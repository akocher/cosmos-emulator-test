# encoding: ascii-8bit

Gem::Specification.new do |s|
  s.name = 'openc3-cosmos-steering'
  s.summary = 'OpenC3 COSMOS steering/servo MQTT emulator target'
  s.description = <<~DESC
    Minimal COSMOS plugin that talks to a Python steering/servo emulator over
    MQTT. Intended as a connectivity smoke test before real hardware exists.
  DESC
  s.license = 'MIT'
  s.authors = ['Alex']
  s.email = ['alex@example.com']
  s.homepage = 'https://github.com/OpenC3/cosmos'

  s.platform = Gem::Platform::RUBY
  s.files = Dir.glob('{targets,lib,tools,microservices}/**/*') +
            %w[Rakefile LICENSE.txt README.md plugin.txt]
  s.version = ENV['VERSION'] || '1.0.0'
end
