# frozen_string_literal: true

require "rails_helper"

RSpec.describe "Team account acceptance baseline", type: :request do
  it "opens the moderator's existing answer from a signed-in session" do
    admin = Fabricate(:admin)
    moderator = Fabricate(:moderator, username: "Support", name: "Support")
    group = Fabricate(:group, automatic_membership_email_domains: "staff.example.com")
    2.times { group.add_owner(Fabricate(:user)) }
    2.times { group.add(Fabricate(:user)) }
    outsider = Fabricate(:user)
    selected = Fabricate(:category)
    unselected = Fabricate(:category)
    topic = Fabricate(:topic, user: moderator, category: selected)
    answer = Fabricate(:post, user: moderator, topic: topic)
    topic.update!(closed: true)
    badge = Fabricate(:user_badge, user: moderator, granted_by: admin)

    sign_in(moderator)
    get "/session/current.json"
    expect(response.parsed_body.fetch("current_user")).to include(
      "id" => moderator.id,
      "username" => "Support",
      "moderator" => true,
    )

    get "/posts/#{answer.id}.json"
    expect(response.parsed_body).to include("id" => answer.id, "username" => "Support")
    expect(group.group_users.where(owner: true).count).to eq(2)
    expect(group.users.count).to eq(4)
    expect(group.users).not_to include(outsider)
    expect(topic.category_id).not_to eq(unselected.id)
    expect(moderator.user_badges).to include(badge)
    expect(ActionMailer::Base.delivery_method).to eq(:test)
  end
end
