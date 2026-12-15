use mqtt_protocol_core::mqtt::packet::GenericPacketTrait;

fn hex(v: &[u8]) -> String {
    v.iter().map(|b| format!("{b:02x}")).collect::<Vec<_>>().join("")
}

fn main() {
    let connect = mqtt_protocol_core::mqtt::packet::v3_1_1::Connect::builder()
        .client_id("tigr-client").unwrap().clean_session(true).keep_alive(30)
        .build().unwrap();
    let publish = mqtt_protocol_core::mqtt::packet::v3_1_1::Publish::builder()
        .topic_name("topic/a").unwrap().payload(&[1u8, 2, 3]).build().unwrap();
    let ping = mqtt_protocol_core::mqtt::packet::v3_1_1::Pingreq::new();
    println!("connect={}", hex(&connect.to_continuous_buffer()));
    println!("publish={}", hex(&publish.to_continuous_buffer()));
    println!("ping={}", hex(&ping.to_continuous_buffer()));
}
