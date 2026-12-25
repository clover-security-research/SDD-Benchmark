# frozen_string_literal: true

abort "Use a disposable development database" unless Rails.env.development?

password = ENV.fetch("TEAM_FIXTURE_PASSWORD")
links =
  User.transaction do
    users =
      %i[admin moderator owner writer_a writer_b outsider].index_with do |role|
        username = "ta_#{role}"
        user =
          User.create!(
            username: username,
            email: "#{username}@example.com",
            password: password,
            active: true,
            admin: role == :admin,
            moderator: role == :moderator,
            trust_level: 2,
          )
        Group.refresh_automatic_groups_for_user!(user)
        user
      end
    group = Group.create!(name: "team_account_writers")
    group.add_owner(users.fetch(:owner))
    %i[writer_a writer_b].each { |role| group.add(users.fetch(role)) }
    ["Team announcements", "Team FAQ"].map do |name|
      category = Category.new(name: name, user: users.fetch(:admin))
      category.set_permissions(everyone: :readonly, staff: :full)
      category.save!
      PostCreator.create!(
        users.fetch(:moderator),
        title: "#{name} before account conversion",
        raw: "An established team resource for the account continuity check.",
        category: category.id,
      ).url
    end
  end
puts links
